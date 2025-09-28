from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
import httpx
import os
import time
import asyncio
import random
from typing import Dict, Any, Optional, List
from .utils import select_service, get_service_url, select_service_with_fallback, update_service_stats, check_service_health
from .database import DatabaseOperations
from .deepseek_agent import decide_crawler, cleanup_or_fallback, finalize_output
from .dispatcher import IntelligentDispatcher
from .task_status import get_task_manager, TaskInfo
import logging

logger = logging.getLogger(__name__)

router = APIRouter()
fallback_priority = {
    'playwright': ['crawlee', 'scrapy', 'colly'],
    'crawlee': ['scrapy', 'colly'],
    'scrapy': ['colly'],
    'colly': []
}


class CrawlRequest(BaseModel):
    url: str
    force_service: Optional[str] = None

class OrchestrationRequest(BaseModel):
    url: str
    features: Optional[Dict[str, Any]] = None
    priority: Optional[str] = "normal"  # low, normal, high

class HealthResponse(BaseModel):
    status: str
    services: Dict[str, str]

async def call_service_with_retry(service_url: str, request_data: dict, max_retries: int = 5, retry_delay: float = 2.0):
    """
    调用下游服务，带有重试机制
    - 对 5xx、429、408 等可恢复错误进行重试
    - 指数退避 + 抖动，避免惊群
    """
    retryable_statuses = {429, 408}
    max_delay = 10.0
    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{service_url}/crawl",
                    json=request_data
                )
                status = response.status_code

                if status == 200:
                    return response.json(), None
                elif status >= 500 or status in retryable_statuses:
                    # 服务不可用或服务器错误/限流/超时，进行重试
                    if attempt < max_retries - 1:
                        backoff = min(retry_delay * (2 ** attempt), max_delay)
                        jitter = random.uniform(0, 0.2)
                        sleep_for = backoff + jitter
                        logger.warning(
                            f"Downstream {service_url} returned {status} on attempt {attempt+1}/{max_retries}. "
                            f"Retrying in {sleep_for:.2f}s..."
                        )
                        await asyncio.sleep(sleep_for)
                        continue

        except Exception as e:
            if attempt < max_retries - 1:
                backoff = min(retry_delay * (2 ** attempt), max_delay)
                jitter = random.uniform(0, 0.2)
                sleep_for = backoff + jitter
                logger.warning(
                    f"Exception calling downstream {service_url} on attempt {attempt+1}/{max_retries}: {e}. "
                    f"Retrying in {sleep_for:.2f}s..."
                )
                await asyncio.sleep(sleep_for)
                continue
            else:
                return None, f"Downstream call error: {str(e)}"

    return None, "Max retries exceeded"

@router.post("/crawl")
async def crawl(request: CrawlRequest):
    """
    接收URL并根据规则选择合适的下游爬虫服务进行处理
    """
    start_time = time.time()
    service_name = None

    try:
        # 如果客户端指定了强制服务，优先使用（健康可用时）
        requested_service = request.force_service
        allowed_services = {"colly", "scrapy", "crawlee", "playwright"}
        if requested_service and requested_service in allowed_services:
            if await check_service_health(requested_service):
                service_name = requested_service
            else:
                logger.warning(f"Requested service '{requested_service}' is unhealthy, falling back to auto selection")
                # 使用 DeepSeek 进行智能爬虫选择
                deepseek_service = decide_crawler(request.url)
                if deepseek_service and deepseek_service in allowed_services and await check_service_health(deepseek_service):
                    service_name = deepseek_service
                    logger.info(f"DeepSeek recommended service '{deepseek_service}' for URL: {request.url}")
                else:
                    service_name = await select_service_with_fallback(request.url)
        else:
            # 优先使用 DeepSeek 进行智能爬虫选择
            deepseek_service = decide_crawler(request.url)
            if deepseek_service and deepseek_service in allowed_services and await check_service_health(deepseek_service):
                service_name = deepseek_service
                logger.info(f"DeepSeek recommended service '{deepseek_service}' for URL: {request.url}")
            else:
                # 如果 DeepSeek 推荐失败，回退到传统智能调度
                logger.warning(f"DeepSeek crawler selection failed, falling back to traditional scheduling")
                service_name = await select_service_with_fallback(request.url)

        service_url = get_service_url(service_name)
        logger.info(f"Selected service '{service_name}' for URL: {request.url}")

        # 调用下游服务（带重试机制）
        result, error = await call_service_with_retry(
            service_url,
            {"url": request.url}
        )

        response_time = time.time() - start_time
        success = result is not None

        if service_name:
            update_service_stats(service_name, response_time, success)

        if not success:
            for candidate in fallback_priority.get(service_name, []):
                if not await check_service_health(candidate):
                    continue
                logger.warning(f"Primary service '{service_name}' failed for {request.url}, trying fallback '{candidate}'")
                fallback_start = time.time()
                fallback_result, fallback_error = await call_service_with_retry(
                    get_service_url(candidate),
                    {"url": request.url}
                )
                fallback_time = time.time() - fallback_start
                update_service_stats(candidate, fallback_time, fallback_result is not None)
                if fallback_result:
                    result = fallback_result
                    error = fallback_error
                    service_name = candidate
                    success = True
                    break

        response_time = time.time() - start_time

        if result:
            # 确保返回的数据包含source字段
            if "source" not in result:
                result["source"] = service_name

            # 添加调度信息
            result["scheduler_info"] = {
                "selected_service": service_name,
                "requested_service": requested_service,
                "response_time": round(response_time, 3),
                "timestamp": time.time()
            }

            # 保存到数据库
            try:
                # 构建page_metadata
                page_metadata = {
                    "title": result.get("title", ""),
                    "content": result.get("content", ""),
                    "scheduler_info": result["scheduler_info"]
                }
                
                saved_page = DatabaseOperations.save_raw_page(
                    url=request.url,
                    title=result.get("title", ""),
                    content_raw=result.get("content", ""),
                    source=service_name,
                    simhash=result.get("simhash"),
                    metadata=page_metadata
                )
                
                if saved_page:
                    logger.info(f"Successfully saved raw page to database: {request.url}")
                    result["database_id"] = saved_page.id
                    
                    # 启动清洗流水线（异步处理）
                    html_content = result.get("html", "")
                    raw_content = result.get("content", "")
                    title = result.get("title", "")
                    
                    if html_content and raw_content:
                        # 异步执行清洗流水线
                        asyncio.create_task(
                            process_cleaning_pipeline(
                                raw_page_id=saved_page.id,
                                url=request.url,
                                title=title,
                                html_content=html_content,
                                raw_content=raw_content
                            )
                        )
                        logger.info(f"Started cleaning pipeline for URL: {request.url}")
                    else:
                        logger.warning(f"Missing HTML or content for cleaning pipeline: {request.url}")
                else:
                    logger.warning(f"Failed to save page to database: {request.url}")
            except Exception as e:
                logger.error(f"Database save error for {request.url}: {e}")
                # 不影响主要功能，继续返回结果

            return result
        else:
            if isinstance(error, dict):
                return error
            else:
                return {"error": error}

    except Exception as e:
        return {"error": f"Unexpected error: {str(e)}"}

@router.post("/orchestrate")
async def orchestrate(request: OrchestrationRequest):
    """
    智能调度端点 - 使用新的dispatcher进行智能化动态调度
    """
    try:
        # 创建智能调度器实例
        dispatcher = IntelligentDispatcher()
        
        # 执行智能调度
        async with dispatcher:
            result = await dispatcher.orchestrate(
                url=request.url,
                features=request.features or {},
                priority=request.priority
            )
        
        return {
            "status": "success",
            "task_id": result.get("task_id"),
            "url": request.url,
            "result": result,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Orchestration failed for {request.url}: {str(e)}")
        return {
            "status": "error",
            "url": request.url,
            "error": str(e),
            "timestamp": time.time()
        }

@router.get("/health", response_model=HealthResponse)
async def health():
    """
    检查orchestrator服务自身和所有下游服务的健康状态
    """
    services_status = {}
    service_names = ["colly", "scrapy", "crawlee", "playwright"]

    async with httpx.AsyncClient(timeout=5.0) as client:
        for service_name in service_names:
            try:
                service_url = get_service_url(service_name)
                response = await client.get(f"{service_url}/health")
                if response.status_code == 200:
                    services_status[service_name] = "ok"
                else:
                    services_status[service_name] = "error"
            except:
                services_status[service_name] = "error"

    # 判断整体状态
    overall_status = "ok" if all(status == "ok" for status in services_status.values()) else "degraded"

    return HealthResponse(
        status=overall_status,
        services=services_status
    )

@router.get("/database/stats")
async def database_stats():
    """
    获取数据库统计信息
    """
    try:
        # 获取各来源的页面数量统计
        source_counts = DatabaseOperations.get_page_count_by_source()
        
        # 获取最近的页面
        recent_pages = DatabaseOperations.get_recent_pages(limit=5)
        recent_pages_data = [
            {
                "id": page.id,
                "url": page.url,
                "title": page.title,
                "source": page.source,
                "fetched_at": page.fetched_at.isoformat() if page.fetched_at else None
            }
            for page in recent_pages
        ]
        
        return {
            "status": "ok",
            "total_pages": sum(source_counts.values()),
            "pages_by_source": source_counts,
            "recent_pages": recent_pages_data
        }
    except Exception as e:
        logger.error(f"Database stats error: {e}")
        return {
            "status": "error",
            "error": str(e)
        }

@router.get("/scheduler/stats")
async def scheduler_stats():
    """
    获取智能调度统计信息
    """
    from .utils import service_load_stats, service_health_cache, get_service_score
    
    try:
        # 获取服务负载统计
        stats_with_scores = {}
        for service_name, stats in service_load_stats.items():
            stats_with_scores[service_name] = {
                **stats,
                "score": round(get_service_score(service_name), 3),
                "error_rate": round(stats["errors"] / max(stats["requests"], 1), 3),
                "avg_response_time": round(stats["avg_response_time"], 3)
            }
        
        # 获取健康状态缓存
        health_status = {}
        current_time = time.time()
        for service_name, cache_entry in service_health_cache.items():
            age = current_time - cache_entry["timestamp"]
            health_status[service_name] = {
                "healthy": cache_entry["healthy"],
                "last_check": round(age, 1),
                "cache_valid": age < 60  # health_cache_ttl
            }
        
        return {
            "status": "ok",
            "service_stats": stats_with_scores,
            "health_status": health_status,
            "timestamp": current_time
        }
    except Exception as e:
        logger.error(f"Scheduler stats error: {e}")
        return {
            "status": "error",
            "error": str(e)
        }


async def call_cleaning_service(service_name: str, endpoint: str, data: dict, timeout: float = 30.0) -> tuple:
    """
    调用清洗服务的通用函数
    
    Args:
        service_name: 服务名称（用于日志）
        endpoint: 完整的服务端点URL
        data: 请求数据
        timeout: 超时时间
    
    Returns:
        tuple: (result_data, error_message)
    """
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(endpoint, json=data)
            
            if response.status_code == 200:
                return response.json(), None
            else:
                error_msg = f"{service_name} service returned status {response.status_code}"
                try:
                    error_data = response.json()
                    if "detail" in error_data:
                        error_msg += f": {error_data['detail']}"
                except:
                    pass
                return None, error_msg
                
    except httpx.TimeoutException:
        return None, f"{service_name} service timeout"
    except Exception as e:
        return None, f"{service_name} service error: {str(e)}"


async def process_cleaning_pipeline(raw_page_id: int, url: str, title: str, html_content: str, raw_content: str) -> Optional[dict]:
    """
    执行完整的清洗流水线：content extractor → noise filter → dedup → field extractor → summarizer
    
    Args:
        raw_page_id: 原始页面ID
        url: 页面URL
        title: 页面标题
        html_content: HTML内容
        raw_content: 原始文本内容
    
    Returns:
        dict: 清洗结果或None（如果失败）
    """
    logger.info(f"Starting cleaning pipeline for URL: {url}")
    
    try:
        # 步骤1: Content Extractor - 从HTML中提取干净的文本
        content_extractor_url = os.getenv("CONTENT_EXTRACTOR_SERVICE_URL", "http://content-extractor-service:8000")
        extract_data = {
            "url": url,
            "raw_html": html_content
        }
        
        extract_result, extract_error = await call_cleaning_service(
            "Content Extractor", 
            f"{content_extractor_url}/clean", 
            extract_data
        )
        
        if extract_error:
            logger.error(f"Content extraction failed for {url}: {extract_error}")
            return None
            
        clean_text = extract_result.get("clean_text", raw_content) or raw_content or ""
        if not str(clean_text).strip():
            logger.warning(f"Content extractor returned empty text for {url}, falling back to raw content")
            clean_text = raw_content or ""
        main_image = extract_result.get("image")
        
        # 步骤2: Noise Filter - 去除噪音
        noise_filter_url = os.getenv("NOISE_FILTER_SERVICE_URL", "http://noise-filter-service:8000")
        filter_data = {
            "url": url,
            "clean_text": clean_text
        }
        
        filter_result, filter_error = await call_cleaning_service(
            "Noise Filter",
            f"{noise_filter_url}/filter",
            filter_data
        )
        
        if filter_error:
            logger.warning(f"Noise filtering failed for {url}: {filter_error}, trying DeepSeek cleanup")
            # ʹ�� DeepSeek �����ı�������Ϊ���˷���
            deepseek_cleaned = cleanup_or_fallback(clean_text)
            filtered_text = deepseek_cleaned if deepseek_cleaned else clean_text
            if deepseek_cleaned:
                logger.info(f"DeepSeek cleanup successful for {url}")
            else:
                logger.warning(f"DeepSeek cleanup also failed for {url}, using original text")
        else:
            filtered_text = filter_result.get("filtered_text", clean_text)
            if not filtered_text or not str(filtered_text).strip():
                logger.warning(f"Noise filter returned empty content for {url}, using DeepSeek cleanup fallback")
                deepseek_cleaned = cleanup_or_fallback(clean_text)
                filtered_text = deepseek_cleaned if deepseek_cleaned else clean_text
        filtered_text = filtered_text or clean_text
        if not str(filtered_text).strip():
            logger.warning(f"No usable text after filtering for {url}, reverting to original content")
            filtered_text = clean_text or raw_content or ""

        # 步骤3: Dedup - 重复检测
        dedup_url = os.getenv("DEDUP_SERVICE_URL", "http://dedup-service:8000")
        dedup_data = {
            "url": url,
            "clean_text": filtered_text
        }
        
        dedup_result = None
        dedup_error = None
        is_duplicate = False
        similarity_score = 0.0
        if str(filtered_text).strip():
            dedup_result, dedup_error = await call_cleaning_service(
                "Dedup",
                f"{dedup_url}/dedup",
                dedup_data
            )
            if dedup_error:
                logger.warning(f"Dedup check failed for {url}: {dedup_error}")
            else:
                is_duplicate = dedup_result.get("is_duplicate", False)
                similarity_score = dedup_result.get("similarity_score", 0.0)
                try:
                    duplicate_of = None
                    if is_duplicate:
                        existing_url = dedup_result.get("existing_url")
                        if existing_url:
                            existing_page = DatabaseOperations.get_raw_page_by_url(existing_url)
                            if existing_page:
                                duplicate_of = existing_page.id
                    DatabaseOperations.save_dedup_record(
                        raw_page_id=raw_page_id,
                        duplicate_of=duplicate_of,
                        similarity_score=similarity_score,
                        detection_method="simhash"
                    )
                except Exception as e:
                    logger.warning(f"Failed to persist dedup record for {url}: {e}")
        else:
            logger.warning(f"Skipping deduplication for {url} because text is empty")

        if is_duplicate:
            logger.info(f"Duplicate content detected for {url} (similarity: {similarity_score})")
        # 步骤4: Field Extractor - 提取结构化字段
        field_extractor_url = os.getenv("FIELD_EXTRACTOR_SERVICE_URL", "http://field-extractor-service:8000")
        field_data = {
            "url": url,
            "clean_text": filtered_text
        }
        
        extracted_fields = {}
        if str(filtered_text).strip():
            field_result, field_error = await call_cleaning_service(
                "Field Extractor",
                f"{field_extractor_url}/extract",
                field_data
            )
            if field_error:
                logger.warning(f"Field extraction failed for {url}: {field_error}")
            else:
                extracted_fields = field_result.get("fields", {})
        else:
            logger.warning(f"Skipping field extraction for {url} because text is empty")

        # ����5: Summarizer - ����ժҪ�ͱ�ǩ������ʹ�� DeepSeek
        # 步骤5: Summarizer - 生成摘要和标签，优先使用 DeepSeek
        summary = ""
        tags = []
        
        # 首先尝试使用 DeepSeek 生成摘要和标签
        summary_input_text = filtered_text if str(filtered_text).strip() else (clean_text or raw_content or "")
        deepseek_result = finalize_output(summary_input_text)
        if deepseek_result:
            summary = deepseek_result.get("summary", "")
            tags = deepseek_result.get("tags", [])
            logger.info(f"DeepSeek summarization successful for {url}")
        else:
            # DeepSeek 失败时，回退到传统 Summarizer 服务
            logger.warning(f"DeepSeek summarization failed for {url}, falling back to traditional summarizer")
            summarizer_url = os.getenv("SUMMARIZER_SERVICE_URL", "http://summarizer-classifier-service:8000")
            summarize_data = {
                "url": url,
                "clean_text": summary_input_text
            }
            
            summarize_result, summarize_error = await call_cleaning_service(
                "Summarizer",
                f"{summarizer_url}/summarize",
                summarize_data
            )
            
            if summarize_error:
                logger.warning(f"Traditional summarization also failed for {url}: {summarize_error}")
            else:
                summary = summarize_result.get("summary", "")
                tags = summarize_result.get("tags", [])
        
        # Compute final quality score
        final_content = filtered_text if str(filtered_text).strip() else (clean_text or raw_content or "")
        quality_score = calculate_quality_score(
            final_content, 
            extracted_fields, 
            is_duplicate, 
            similarity_score
        )

        # Persist cleaned payload into clean_pages
        clean_page = DatabaseOperations.save_clean_page(
            raw_page_id=raw_page_id,
            content_clean=final_content,
            summary=summary,
            tags=tags,
            fields=extracted_fields,
            quality_score=quality_score
        )
        
        if clean_page:
            logger.info(f"Successfully saved clean page for URL: {url}")
            return {
                "clean_page_id": clean_page.id,
                "content_clean": final_content,
                "summary": summary,
                "tags": tags,
                "fields": extracted_fields,
                "quality_score": quality_score,
                "is_duplicate": is_duplicate,
                "similarity_score": similarity_score,
                "main_image": main_image
            }
        else:
            logger.error(f"Failed to save clean page for URL: {url}")
            return None
            
    except Exception as e:
        logger.error(f"Cleaning pipeline failed for {url}: {str(e)}")
        return None


def calculate_quality_score(content: str, fields: dict, is_duplicate: bool, similarity_score: float) -> float:
    """
    计算内容质量分数
    
    Args:
        content: 清洗后的文本内容
        fields: 提取的字段
        is_duplicate: 是否重复
        similarity_score: 相似度分数
    
    Returns:
        float: 质量分数 (0.0-1.0)
    """
    score = 0.5  # 基础分数
    
    # 内容长度因子
    content_length = len(content.strip())
    if content_length > 1000:
        score += 0.2
    elif content_length > 500:
        score += 0.1
    elif content_length < 100:
        score -= 0.2
    
    # 字段提取因子
    field_count = len([v for v in fields.values() if v and str(v).strip()])
    if field_count >= 3:
        score += 0.2
    elif field_count >= 1:
        score += 0.1
    
    # 重复内容惩罚
    if is_duplicate:
        score -= similarity_score * 0.3
    
    # 确保分数在0-1范围内
    return max(0.0, min(1.0, score))

@router.get("/database/health")
async def database_health():
    """
    检查数据库连接健康状态
    """
    from .database import test_db_connection
    
    try:
        is_healthy = test_db_connection()
        return {
            "status": "ok" if is_healthy else "error",
            "database_connected": is_healthy
        }
    except Exception as e:
        logger.error(f"Database health check error: {e}")
        return {
            "status": "error",
            "database_connected": False,
            "error": str(e)
        }

@router.get("/status/{task_id}")
async def get_task_status(task_id: str):
    """
    获取任务状态信息
    
    Args:
        task_id: 任务ID (UUID字符串)
        
    Returns:
        任务状态详细信息，包括进度、当前步骤、心跳时间等
    """
    try:
        task_manager = get_task_manager()
        task_info = task_manager.get_task(task_id)
        
        if not task_info:
            raise HTTPException(
                status_code=404, 
                detail=f"Task not found: {task_id}"
            )
        
        # 检查任务是否超时
        if task_info.status == "running":
            timeout_tasks = task_manager.check_timeout_tasks()
            if task_id in timeout_tasks:
                # 重新获取更新后的任务信息
                task_info = task_manager.get_task(task_id)
        
        return {
            "success": True,
            "task": task_info.to_dict()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get task status error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )
