import asyncio
import time
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import aiohttp
import json

from database import db_ops, get_db_session_scope
from deepseek_agent import deepseek_agent
from task_logger import task_logger, TaskLogger
from task_status import get_task_manager, TaskType, TaskStatus, TaskStep
from utils import get_service_url, check_service_health

# 配置日志
logger = logging.getLogger(__name__)

class ActionType(Enum):
    """调度动作类型"""
    SCOUT = "scout"
    USE_COLLY = "use_colly"
    USE_SCRAPY = "use_scrapy"
    USE_CRAWLEE = "use_crawlee"
    USE_PLAYWRIGHT = "use_playwright"
    RUN_CLEANING = "run_cleaning"
    USE_AI_CLEANUP = "use_ai_cleanup"
    EXPORT_MARKDOWN = "export_markdown"
    DONE = "done"

@dataclass
class StepResult:
    """步骤执行结果"""
    success: bool
    data: Any = None
    error: str = None
    duration: float = 0.0
    action: str = None

@dataclass
class TaskContext:
    """任务上下文"""
    url: str
    task_id: str
    features: Dict[str, Any] = None
    priority: str = "normal"
    step: int = 1
    scout_result: Dict = None
    crawler_result: Dict = None
    content_extract_result: Dict = None
    cleaning_results: Dict = None
    previous_steps: List[Dict] = None
    raw_page_id: int = None
    clean_page_id: int = None
    
    def __post_init__(self):
        if self.previous_steps is None:
            self.previous_steps = []

class IntelligentDispatcher:
    """智能调度器 - 实现动态调度逻辑"""
    
    def __init__(self):
        self.task_logger = task_logger
        self.task_manager = get_task_manager()
        self.session = None
        self.max_concurrent_downloads = 5
        self.semaphore = asyncio.Semaphore(self.max_concurrent_downloads)
        
    async def __aenter__(self):
        """异步上下文管理器入口"""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=300)
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()
    
    async def orchestrate(self, url: str, features: Dict[str, Any] = None, priority: str = "normal") -> Dict[str, Any]:
        """主调度入口 - 智能化动态调度"""
        # 创建任务状态记录
        task_id = self.task_manager.create_task(
            url=url, 
            task_type=TaskType.CRAWL.value,
            metadata={
                "features": features or {},
                "priority": priority
            }
        )
        
        context = TaskContext(url=url, task_id=task_id, features=features or {}, priority=priority)
        
        logger.info(f"开始智能调度任务: {task_id}, URL: {url}")
        
        try:
            # 更新任务状态为运行中
            self.task_manager.update_task_status(
                task_id, 
                TaskStatus.RUNNING.value,
                current_step=TaskStep.SCOUT.value,
                progress=0
            )
            
            # 记录任务开始
            await self.task_logger.log_task_start(task_id, url, features or {})
            
            # 执行调度循环
            result = await self._execute_scheduling_loop(context)
            
            # 更新任务状态为完成
            self.task_manager.update_task_status(
                task_id,
                TaskStatus.COMPLETED.value,
                progress=100,
                result_data=result
            )
            
            # 记录任务完成
            await self.task_logger.log_task_complete(task_id, True, result)
            
            logger.info(f"任务 {task_id} 完成")
            return {"task_id": task_id, "result": result}
            
        except Exception as e:
            logger.error(f"任务 {task_id} 失败: {str(e)}")
            
            # 更新任务状态为失败
            self.task_manager.update_task_status(
                task_id,
                TaskStatus.FAILED.value,
                error_message=str(e),
                error_details={"exception_type": type(e).__name__}
            )
            
            await self.task_logger.log_task_complete(task_id, False, {"error": str(e)})
            raise
    
    async def _execute_scheduling_loop(self, context: TaskContext) -> Dict[str, Any]:
        """执行调度循环逻辑"""
        max_steps = 20  # 防止无限循环
        
        while context.step <= max_steps:
            logger.info(f"执行步骤 {context.step}")
            
            # 更新心跳
            self.task_manager.update_heartbeat(context.task_id)
            
            # 决定下一步动作
            next_action = await self._decide_next_step(context)
            
            if next_action["action"] == ActionType.DONE.value:
                logger.info("调度完成")
                break
                
            # 更新任务进度和当前步骤
            progress = min(int((context.step / max_steps) * 100), 95)  # 保留5%给最终处理
            current_step = self._map_action_to_step(next_action["action"])
            
            self.task_manager.update_task_status(
                context.task_id,
                TaskStatus.RUNNING.value,
                current_step=current_step,
                progress=progress
            )
            
            # 执行动作
            step_result = await self._execute_action(context, next_action)
            
            # 记录步骤结果
            context.previous_steps.append({
                "step": context.step,
                "action": next_action["action"],
                "reason": next_action["reason"],
                "success": step_result.success,
                "duration": step_result.duration,
                "error": step_result.error
            })
            
            # 记录到数据库
            await self.task_logger.log_step(
                context.task_id, 
                context.step, 
                next_action["action"], 
                step_result.success, 
                step_result.duration,
                step_result.error
            )
            
            context.step += 1
            
        # 返回最终结果
        return await self._build_final_result(context)
    
    async def _decide_next_step(self, context: TaskContext) -> Dict[str, str]:
        """决定下一步动作"""
        try:
            # 检查是否已经完成所有必要步骤
            executed_actions = [step["action"] for step in context.previous_steps]
            
            # 取消对SCOUT的强制兜底，允许DeepSeek在包含executed_actions的上下文中做决策
            # （重复动作的统一检查在下方进行）
            
            # 构建决策上下文
            decision_context = {
                "step": context.step,
                "url": context.url,
                "scout_result": context.scout_result,
                "crawler_result": context.crawler_result,
                "content_extract_result": context.content_extract_result,
                "cleaning_results": context.cleaning_results,
                "previous_steps": context.previous_steps,
                "executed_actions": executed_actions
            }
            
            # 使用DeepSeek决定下一步
            action = deepseek_agent.decide_next_step(decision_context)
            
            # 防止重复执行相同动作
            if action in executed_actions and action != ActionType.DONE.value:
                logger.warning(f"DeepSeek建议重复动作 {action}，使用兜底逻辑")
                return await self._fallback_decision(context)
            
            decision = {
                "action": action,
                "reason": f"DeepSeek智能决策: {action}"
            }
            
            logger.info(f"DeepSeek决策: {decision}")
            return decision
            
        except Exception as e:
            logger.error(f"决策失败: {str(e)}")
            # 兜底逻辑
            return await self._fallback_decision(context)
    
    async def _fallback_decision(self, context: TaskContext) -> Dict[str, str]:
        """兜底决策逻辑"""
        # 获取已执行的动作列表
        executed_actions = [step["action"] for step in context.previous_steps]
        
        # 简单的状态机逻辑，但要避免重复执行
        if not context.scout_result and ActionType.SCOUT.value not in executed_actions:
            return {"action": ActionType.SCOUT.value, "reason": "开始侦察"}
        elif not context.crawler_result and ActionType.USE_PLAYWRIGHT.value not in executed_actions:
            return {"action": ActionType.USE_PLAYWRIGHT.value, "reason": "开始爬取"}
        elif not context.content_extract_result and "extract_content" not in executed_actions:
            return {"action": "extract_content", "reason": "提取内容"}
        elif not context.cleaning_results and ActionType.RUN_CLEANING.value not in executed_actions:
            return {"action": ActionType.RUN_CLEANING.value, "reason": "开始清理"}
        elif ActionType.EXPORT_MARKDOWN.value not in executed_actions:
            return {"action": ActionType.EXPORT_MARKDOWN.value, "reason": "导出结果"}
        else:
            # 所有步骤都已完成
            return {"action": ActionType.DONE.value, "reason": "任务完成"}
    
    async def _execute_action(self, context: TaskContext, action: Dict[str, str]) -> StepResult:
        """执行具体动作"""
        action_type = action["action"]
        start_time = time.time()
        
        try:
            if action_type in [ActionType.USE_COLLY.value, ActionType.USE_SCRAPY.value, 
                             ActionType.USE_CRAWLEE.value, ActionType.USE_PLAYWRIGHT.value]:
                result = await self._execute_crawler(context, action_type)
                
            elif action_type == "scout":
                result = await self._execute_scout(context)
                
            elif action_type == "extract_content":
                result = await self._execute_content_extraction(context)
                
            elif action_type == ActionType.RUN_CLEANING.value:
                result = await self._execute_cleaning_pipeline(context)
                
            elif action_type == ActionType.USE_AI_CLEANUP.value:
                result = await self._execute_ai_cleanup(context)
                
            elif action_type == ActionType.EXPORT_MARKDOWN.value:
                result = await self._execute_markdown_export(context)
                
            else:
                result = StepResult(success=False, error=f"未知动作: {action_type}")
                
            result.duration = time.time() - start_time
            result.action = action_type
            
            return result
            
        except Exception as e:
            logger.error(f"执行动作 {action_type} 失败: {str(e)}")
            return StepResult(
                success=False, 
                error=str(e), 
                duration=time.time() - start_time,
                action=action_type
            )
    
    async def _execute_scout(self, context: TaskContext) -> StepResult:
        """执行侦察"""
        try:
            playwright_url = get_service_url("playwright")
            scout_url = f"{playwright_url}/scout"
            
            async with self.session.post(scout_url, json={"url": context.url}) as response:
                if response.status == 200:
                    scout_data = await response.json()
                    context.scout_result = scout_data
                    return StepResult(success=True, data=scout_data)
                else:
                    error_text = await response.text()
                    return StepResult(success=False, error=f"Scout失败: {error_text}")
                    
        except Exception as e:
            return StepResult(success=False, error=f"Scout异常: {str(e)}")
    
    async def _execute_crawler(self, context: TaskContext, crawler_type: str) -> StepResult:
        """执行爬虫"""
        try:
            # 映射爬虫类型到服务名
            service_map = {
                ActionType.USE_COLLY.value: "colly",
                ActionType.USE_SCRAPY.value: "scrapy", 
                ActionType.USE_CRAWLEE.value: "crawlee",
                ActionType.USE_PLAYWRIGHT.value: "playwright"
            }
            
            service_name = service_map.get(crawler_type)
            if not service_name:
                return StepResult(success=False, error=f"未知爬虫类型: {crawler_type}")
            
            # 检查服务健康状态
            if not await check_service_health(service_name):
                return StepResult(success=False, error=f"服务 {service_name} 不可用")
            
            service_url = get_service_url(service_name)
            crawl_url = f"{service_url}/crawl"
            
            async with self.session.post(crawl_url, json={"url": context.url}) as response:
                if response.status == 200:
                    crawler_data = await response.json()
                    context.crawler_result = crawler_data
                    
                    # 保存原始页面数据
                    if "content" in crawler_data:
                        context.raw_page_id = await db_ops.save_raw_page(
                            url=context.url,
                            content=crawler_data["content"],
                            source=service_name,
                            metadata=crawler_data.get("metadata", {})
                        )
                    
                    return StepResult(success=True, data=crawler_data)
                else:
                    error_text = await response.text()
                    return StepResult(success=False, error=f"爬虫失败: {error_text}")
                    
        except Exception as e:
            return StepResult(success=False, error=f"爬虫异常: {str(e)}")
    
    async def _execute_content_extraction(self, context: TaskContext) -> StepResult:
        """执行内容提取"""
        try:
            if not context.crawler_result or "content" not in context.crawler_result:
                return StepResult(success=False, error="没有爬虫结果可供提取")
            
            extractor_url = get_service_url("content-extractor")
            extract_url = f"{extractor_url}/extract"
            
            payload = {
                "html": context.crawler_result["content"],
                "url": context.url
            }
            
            async with self.session.post(extract_url, json=payload) as response:
                if response.status == 200:
                    extract_data = await response.json()
                    context.content_extract_result = extract_data
                    return StepResult(success=True, data=extract_data)
                else:
                    error_text = await response.text()
                    return StepResult(success=False, error=f"内容提取失败: {error_text}")
                    
        except Exception as e:
            return StepResult(success=False, error=f"内容提取异常: {str(e)}")
    
    async def _execute_cleaning_pipeline(self, context: TaskContext) -> StepResult:
        """执行清理管道"""
        try:
            if not context.content_extract_result:
                return StepResult(success=False, error="没有内容提取结果可供清理")
            
            # 获取内容预览
            content_preview = context.content_extract_result.get("text", "")[:500]
            
            # 使用DeepSeek决定需要的清理动作
            actions = deepseek_agent.decide_cleaning_actions(content_preview, context.features or {})
            
            logger.info(f"清理决策: {actions}")
            
            # 并发执行所需的清理模块
            cleaning_tasks = []
            
            for action in actions:
                if action == "noise-filter":
                    cleaning_tasks.append(self._run_noise_filter(context))
                elif action == "dedup":
                    cleaning_tasks.append(self._run_deduplication(context))
                elif action == "field-extractor":
                    cleaning_tasks.append(self._run_field_extraction(context))
                elif action == "summarizer":
                    cleaning_tasks.append(self._run_summarizer(context))
            
            # 并发执行清理任务
            if cleaning_tasks:
                cleaning_results = await asyncio.gather(*cleaning_tasks, return_exceptions=True)
                
                # 聚合结果
                aggregated_result = await self._aggregate_cleaning_results(
                    context, actions, cleaning_results
                )
                
                context.cleaning_results = aggregated_result
                return StepResult(success=True, data=aggregated_result)
            else:
                # 没有需要额外清理的动作
                context.cleaning_results = context.content_extract_result
                return StepResult(success=True, data=context.content_extract_result)
                
        except Exception as e:
            return StepResult(success=False, error=f"清理管道异常: {str(e)}")
    
    async def _run_noise_filter(self, context: TaskContext) -> Dict[str, Any]:
        """运行噪音过滤"""
        try:
            filter_url = get_service_url("noise-filter")
            async with self.session.post(f"{filter_url}/filter", 
                                       json=context.content_extract_result) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"噪音过滤失败: {await response.text()}")
        except Exception as e:
            logger.error(f"噪音过滤异常: {str(e)}")
            return {"error": str(e)}
    
    async def _run_deduplication(self, context: TaskContext) -> Dict[str, Any]:
        """运行去重"""
        try:
            dedup_url = get_service_url("dedup")
            async with self.session.post(f"{dedup_url}/dedup", 
                                       json=context.content_extract_result) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"去重失败: {await response.text()}")
        except Exception as e:
            logger.error(f"去重异常: {str(e)}")
            return {"error": str(e)}
    
    async def _run_field_extraction(self, context: TaskContext) -> Dict[str, Any]:
        """运行字段提取"""
        try:
            extractor_url = get_service_url("field-extractor")
            async with self.session.post(f"{extractor_url}/extract", 
                                       json=context.content_extract_result) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"字段提取失败: {await response.text()}")
        except Exception as e:
            logger.error(f"字段提取异常: {str(e)}")
            return {"error": str(e)}
    
    async def _run_summarizer(self, context: TaskContext) -> Dict[str, Any]:
        """运行摘要生成"""
        try:
            summarizer_url = get_service_url("summarizer-classifier")
            async with self.session.post(f"{summarizer_url}/summarize", 
                                       json=context.content_extract_result) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    raise Exception(f"摘要生成失败: {await response.text()}")
        except Exception as e:
            logger.error(f"摘要生成异常: {str(e)}")
            return {"error": str(e)}
    
    async def _aggregate_cleaning_results(self, context: TaskContext, 
                                        actions: List[str], 
                                        results: List[Any]) -> Dict[str, Any]:
        """聚合清理结果"""
        aggregated = context.content_extract_result.copy()
        
        for i, action in enumerate(actions):
            if i < len(results) and not isinstance(results[i], Exception):
                result = results[i]
                if "error" not in result:
                    # 合并结果
                    if action == "noise-filter" and "filtered_text" in result:
                        aggregated["text"] = result["filtered_text"]
                    elif action == "field-extractor" and "fields" in result:
                        aggregated["fields"] = result["fields"]
                    elif action == "summarizer" and "summary" in result:
                        aggregated["summary"] = result["summary"]
                        aggregated["tags"] = result.get("tags", [])
        
        return aggregated
    
    async def _execute_ai_cleanup(self, context: TaskContext) -> StepResult:
        """执行AI兜底清理"""
        try:
            # 获取需要清理的内容
            content_to_clean = ""
            if context.cleaning_results:
                content_to_clean = context.cleaning_results.get("text", "")
            elif context.content_extract_result:
                content_to_clean = context.content_extract_result.get("text", "")
            elif context.crawler_result:
                content_to_clean = context.crawler_result.get("content", "")
            
            if not content_to_clean:
                return StepResult(success=False, error="没有内容可供AI清理")
            
            # 使用DeepSeek进行兜底清理
            cleaned_content = deepseek_agent.cleanup_or_fallback(content_to_clean)
            
            # 更新清理结果
            if not context.cleaning_results:
                context.cleaning_results = {}
            
            context.cleaning_results["text"] = cleaned_content
            context.cleaning_results["ai_cleaned"] = True
            
            return StepResult(success=True, data=context.cleaning_results)
            
        except Exception as e:
            return StepResult(success=False, error=f"AI清理异常: {str(e)}")
    
    async def _execute_markdown_export(self, context: TaskContext) -> StepResult:
        """执行Markdown导出"""
        try:
            # 准备导出数据
            export_data = context.cleaning_results or context.content_extract_result
            
            if not export_data:
                return StepResult(success=False, error="没有数据可供导出")
            
            # 调用md-exporter服务
            exporter_url = get_service_url("md-exporter")
            export_url = f"{exporter_url}/export"
            
            payload = {
                "url": context.url,
                "content": export_data
            }
            
            async with self.session.post(export_url, json=payload) as response:
                if response.status == 200:
                    export_result = await response.json()
                    
                    # 使用DeepSeek进行最终美化
                    markdown_text = export_result.get("markdown", "")
                    finalization = deepseek_agent.finalize_output(markdown_text)
                    finalized_result = {
                        "markdown": markdown_text,
                        "summary": finalization.get("summary", ""),
                        "tags": finalization.get("tags", [])
                    }
                    
                    # 保存清理后的页面数据
                    if context.raw_page_id:
                        context.clean_page_id = await db_ops.save_clean_page(
                            raw_page_id=context.raw_page_id,
                            cleaned_content=finalized_result.get("markdown", ""),
                            summary=finalized_result.get("summary", ""),
                            tags=finalized_result.get("tags", []),
                            fields=export_data.get("fields", {}),
                            quality_score=self._calculate_quality_score(finalized_result)
                        )
                    
                    return StepResult(success=True, data=finalized_result)
                else:
                    error_text = await response.text()
                    return StepResult(success=False, error=f"导出失败: {error_text}")
                    
        except Exception as e:
            return StepResult(success=False, error=f"导出异常: {str(e)}")
    
    def _calculate_quality_score(self, result: Dict[str, Any]) -> float:
        """计算内容质量分数"""
        score = 0.0
        
        # 基于内容长度
        markdown = result.get("markdown", "")
        if len(markdown) > 1000:
            score += 0.4
        elif len(markdown) > 500:
            score += 0.2
        
        # 基于摘要质量
        summary = result.get("summary", "")
        if len(summary) > 50:
            score += 0.3
        
        # 基于标签数量
        tags = result.get("tags", [])
        if len(tags) >= 3:
            score += 0.3
        elif len(tags) >= 1:
            score += 0.1
        
        return min(score, 1.0)
    
    def _map_action_to_step(self, action: str) -> str:
        """将动作类型映射到任务步骤"""
        action_to_step = {
            ActionType.SCOUT.value: TaskStep.SCOUT.value,
            ActionType.CRAWL.value: TaskStep.CRAWL.value,
            ActionType.CONTENT_EXTRACT.value: TaskStep.EXTRACT.value,
            ActionType.CLEAN.value: TaskStep.CLEAN.value,
            ActionType.AI_CLEANUP.value: TaskStep.AI_CLEANUP.value,
            ActionType.MARKDOWN_EXPORT.value: TaskStep.EXPORT.value,
            ActionType.DONE.value: TaskStep.COMPLETED.value
        }
        return action_to_step.get(action, TaskStep.PROCESSING.value)
    
    async def _build_final_result(self, context: TaskContext) -> Dict[str, Any]:
        """构建最终结果"""
        return {
            "task_id": context.task_id,
            "url": context.url,
            "steps_executed": len(context.previous_steps),
            "raw_page_id": context.raw_page_id,
            "clean_page_id": context.clean_page_id,
            "final_content": context.cleaning_results,
            "execution_summary": {
                "total_steps": context.step - 1,
                "successful_steps": len([s for s in context.previous_steps if s["success"]]),
                "total_duration": sum([s["duration"] for s in context.previous_steps]),
                "actions_taken": [s["action"] for s in context.previous_steps]
            }
        }

# 全局调度器实例
dispatcher = IntelligentDispatcher()