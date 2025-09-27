from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
import os
import asyncio
from typing import Dict, Any, Optional, List
from .utils import select_service, get_service_url
from .database import db_ops
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

class CrawlRequest(BaseModel):
    url: str

class HealthResponse(BaseModel):
    status: str
    services: Dict[str, str]

async def call_service_with_retry(service_url: str, request_data: dict, max_retries: int = 5, retry_delay: float = 2.0):
    """
    调用下游服务，带有重试机制
    """
    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{service_url}/crawl",
                    json=request_data
                )
                
                if response.status_code == 200:
                    return response.json(), None
                elif response.status_code == 503 or response.status_code >= 500:
                    # 服务不可用或服务器错误，进行重试
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_delay)
                        continue
                    else:
                        return None, f"Service returned status {response.status_code} after {max_retries} attempts"
                else:
                    # 其他错误状态码，不重试
                    try:
                        error_data = response.json()
                        return None, error_data
                    except:
                        return None, f"Service returned status {response.status_code}"
                        
        except (httpx.TimeoutException, httpx.ConnectError, httpx.RequestError) as e:
            # 连接失败或超时，进行重试
            if attempt < max_retries - 1:
                await asyncio.sleep(retry_delay)
                continue
            else:
                return None, f"Connection failed after {max_retries} attempts: {str(e)}"
        except Exception as e:
            return None, f"Unexpected error: {str(e)}"
    
    return None, "service unavailable"

@router.post("/crawl")
async def crawl(request: CrawlRequest):
    """
    接收URL并根据规则选择合适的下游爬虫服务进行处理
    """
    try:
        # 根据URL选择合适的服务
        service_name = select_service(request.url)
        service_url = get_service_url(service_name)
        
        # 调用下游服务（带重试机制）
        result, error = await call_service_with_retry(
            service_url, 
            {"url": request.url}
        )
        
        if result:
            # 确保返回的数据包含source字段
            if "source" not in result:
                result["source"] = service_name
            
            # 保存到数据库
            try:
                saved_page = db_ops.save_raw_page(
                    url=request.url,
                    title=result.get("title", ""),
                    content_raw=result.get("content", ""),
                    source=service_name,
                    simhash=result.get("simhash")
                )
                if saved_page:
                    logger.info(f"Successfully saved page to database: {request.url}")
                    result["database_id"] = saved_page.id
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
        source_counts = db_ops.get_page_count_by_source()
        
        # 获取最近的页面
        recent_pages = db_ops.get_recent_pages(limit=5)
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
