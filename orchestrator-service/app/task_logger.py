import asyncio
import time
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import json
from sqlalchemy import text

from database import db_ops, get_db_session_scope

# 配置日志
logger = logging.getLogger(__name__)

import json
import time
from typing import Any, Dict, Optional

try:
    from .utils import safe_str, safe_json
except Exception:
    from utils import safe_str, safe_json

class TaskLogger:
    """任务日志记录器 - 记录任务执行过程到task_logs表"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
    
    async def log_task_start(self, task_id: str, url: str, 
                           features: Optional[Dict[str, Any]] = None) -> None:
        """记录任务开始"""
        try:
            with get_db_session_scope() as session:
                # 插入任务开始记录
                insert_query = """
                    INSERT INTO task_logs (
                        task_id, url, features, chosen_path, 
                        start_time, status, steps
                    ) VALUES (
                        :task_id, :url, :features, :chosen_path,
                        :start_time, :status, :steps
                    )
                """
                
                session.execute(text(insert_query), {
                    "task_id": task_id,
                    "url": url,
                    "features": json.dumps(features or {}, ensure_ascii=False),
                    "chosen_path": json.dumps([], ensure_ascii=False),
                    "start_time": datetime.utcnow(),
                    "status": "running",
                    "steps": json.dumps([], ensure_ascii=False)
                })
                
                session.commit()
                
            self.logger.info(f"任务 {task_id} 开始记录已保存")
            
        except Exception as e:
            self.logger.error(f"记录任务开始失败: {str(e)}")
    
    async def log_step(self, task_id: str, step_number: int, action: str, 
                      success: bool, duration: float, 
                      error: Optional[str] = None) -> None:
        """记录单个步骤"""
        try:
            step_data = {
                "step": step_number,
                "action": action,
                "success": success,
                "duration": duration,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            if error:
                step_data["error"] = error
            
            with get_db_session_scope() as session:
                # 获取当前步骤列表
                select_query = "SELECT steps FROM task_logs WHERE task_id = :task_id"
                result = session.execute(text(select_query), {"task_id": task_id})
                row = result.fetchone()
                
                if row:
                    current_steps = json.loads(row[0] or "[]")
                    current_steps.append(step_data)
                    
                    # 更新步骤列表
                    update_query = """
                        UPDATE task_logs 
                        SET steps = :steps, last_updated = :last_updated
                        WHERE task_id = :task_id
                    """
                    
                    session.execute(text(update_query), {
                        "task_id": task_id,
                        "steps": json.dumps(current_steps, ensure_ascii=False),
                        "last_updated": datetime.utcnow()
                    })
                    session.commit()
                    
            self.logger.debug(f"任务 {task_id} 步骤 {step_number} 记录已保存")
            
        except Exception as e:
            self.logger.warning(f"记录步骤失败，跳过数据库日志: {str(e)}")
            # 继续执行，不影响主要功能
    
    async def log_task_complete(self, task_id: str, success: bool, 
                              result: Dict[str, Any]) -> None:
        """记录任务完成"""
        try:
            with get_db_session_scope() as session:
                # 获取任务开始时间以计算总时长
                select_query = """
                    SELECT start_time, steps FROM task_logs 
                    WHERE task_id = :task_id
                """
                result_row = session.execute(text(select_query), {"task_id": task_id})
                row = result_row.fetchone()
                
                if row:
                    start_time = row[0]
                    steps = json.loads(row[1] or "[]")
                    
                    # 计算总时长
                    end_time = datetime.utcnow()
                    total_duration = (end_time - start_time).total_seconds()
                    
                    # 提取选择的路径
                    chosen_path = [step["action"] for step in steps]
                    
                    # 更新任务完成状态
                    update_query = """
                        UPDATE task_logs SET 
                            status = :status,
                            end_time = :end_time,
                            duration = :duration,
                            chosen_path = :chosen_path,
                            result = :result,
                            success = :success,
                            last_updated = :last_updated
                        WHERE task_id = :task_id
                    """
                    
                    session.execute(text(update_query), {
                        "task_id": task_id,
                        "status": "completed" if success else "failed",
                        "end_time": end_time,
                        "duration": total_duration,
                        "chosen_path": json.dumps(chosen_path, ensure_ascii=False),
                        "result": json.dumps(result, ensure_ascii=False),
                        "success": success,
                        "last_updated": end_time
                    })
                    session.commit()
                    
            status_text = "完成" if success else "失败"
            self.logger.info(f"任务 {task_id} {status_text}记录已保存")
            
        except Exception as e:
            self.logger.warning(f"记录任务完成失败，跳过数据库日志: {str(e)}")
            # 继续执行，不影响主要功能
    
    async def get_task_history(self, limit: int = 100) -> list:
        """获取任务历史记录"""
        try:
            with get_db_session_scope() as session:
                query = """
                    SELECT task_id, url, features, chosen_path, 
                           start_time, end_time, duration, success, status
                    FROM task_logs 
                    ORDER BY start_time DESC 
                    LIMIT :limit
                """
                
                result = session.execute(text(query), {"limit": limit})
                rows = result.fetchall()
                
                history = []
                for row in rows:
                    history.append({
                        "task_id": row[0],
                        "url": row[1],
                        "features": json.loads(row[2] or "{}"),
                        "chosen_path": json.loads(row[3] or "[]"),
                        "start_time": row[4].isoformat() if row[4] else None,
                        "end_time": row[5].isoformat() if row[5] else None,
                        "duration": row[6],
                        "success": row[7],
                        "status": row[8]
                    })
                
                return history
                
        except Exception as e:
            self.logger.error(f"获取任务历史失败: {str(e)}")
            return []
    
    async def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计信息"""
        try:
            with get_db_session_scope() as session:
                # 总任务数和成功率
                stats_query = """
                    SELECT 
                        COUNT(*) as total_tasks,
                        COUNT(CASE WHEN success = true THEN 1 END) as successful_tasks,
                        AVG(duration) as avg_duration,
                        MIN(duration) as min_duration,
                        MAX(duration) as max_duration
                    FROM task_logs 
                    WHERE status = 'completed'
                """
                
                result = session.execute(text(stats_query))
                row = result.fetchone()
                
                if row:
                    total_tasks = row[0] or 0
                    successful_tasks = row[1] or 0
                    success_rate = (successful_tasks / total_tasks * 100) if total_tasks > 0 else 0
                    
                    stats = {
                        "total_tasks": total_tasks,
                        "successful_tasks": successful_tasks,
                        "success_rate": round(success_rate, 2),
                        "avg_duration": round(row[2] or 0, 2),
                        "min_duration": round(row[3] or 0, 2),
                        "max_duration": round(row[4] or 0, 2)
                    }
                    
                    # 最常用的路径统计
                    path_query = """
                        SELECT chosen_path, COUNT(*) as usage_count
                        FROM task_logs 
                        WHERE status = 'completed' AND success = true
                        GROUP BY chosen_path 
                        ORDER BY usage_count DESC 
                        LIMIT 10
                    """
                    
                    path_result = session.execute(text(path_query))
                    path_rows = path_result.fetchall()
                    
                    popular_paths = []
                    for path_row in path_rows:
                        popular_paths.append({
                            "path": json.loads(path_row[0] or "[]"),
                            "usage_count": path_row[1]
                        })
                    
                    stats["popular_paths"] = popular_paths
                    
                    return stats
                else:
                    return {
                        "total_tasks": 0,
                        "successful_tasks": 0,
                        "success_rate": 0,
                        "avg_duration": 0,
                        "min_duration": 0,
                        "max_duration": 0,
                        "popular_paths": []
                    }
                    
        except Exception as e:
            self.logger.error(f"获取性能统计失败: {str(e)}")
            return {}
    
    async def analyze_optimization_opportunities(self) -> Dict[str, Any]:
        """分析优化机会"""
        try:
            with get_db_session_scope() as session:
                # 获取失败率较高的URL模式
                failure_query = """
                    SELECT 
                        SUBSTRING(url FROM 'https?://([^/]+)') as domain,
                        COUNT(*) as total_attempts,
                        COUNT(CASE WHEN success = false THEN 1 END) as failures,
                        AVG(duration) as avg_duration
                    FROM task_logs 
                    WHERE status = 'completed'
                    GROUP BY SUBSTRING(url FROM 'https?://([^/]+)')
                    HAVING COUNT(*) >= 5
                    ORDER BY (COUNT(CASE WHEN success = false THEN 1 END)::float / COUNT(*)) DESC
                    LIMIT 10
                """
                
                result = session.execute(text(failure_query))
                rows = result.fetchall()
                
                problematic_domains = []
                for row in rows:
                    failure_rate = (row[2] / row[1] * 100) if row[1] > 0 else 0
                    if failure_rate > 20:  # 失败率超过20%
                        problematic_domains.append({
                            "domain": row[0],
                            "total_attempts": row[1],
                            "failures": row[2],
                            "failure_rate": round(failure_rate, 2),
                            "avg_duration": round(row[3] or 0, 2)
                        })
                
                # 获取耗时较长的路径
                slow_paths_query = """
                    SELECT chosen_path, AVG(duration) as avg_duration, COUNT(*) as usage_count
                    FROM task_logs 
                    WHERE status = 'completed' AND success = true
                    GROUP BY chosen_path 
                    HAVING COUNT(*) >= 3 AND AVG(duration) > 10
                    ORDER BY AVG(duration) DESC
                    LIMIT 5
                """
                
                slow_result = session.execute(text(slow_paths_query))
                slow_rows = slow_result.fetchall()
                
                slow_paths = []
                for slow_row in slow_rows:
                    slow_paths.append({
                        "path": json.loads(slow_row[0] or "[]"),
                        "avg_duration": round(slow_row[1], 2),
                        "usage_count": slow_row[2]
                    })
                
                return {
                    "problematic_domains": problematic_domains,
                    "slow_paths": slow_paths,
                    "recommendations": self._generate_recommendations(
                        problematic_domains, slow_paths
                    )
                }
                
        except Exception as e:
            self.logger.error(f"分析优化机会失败: {str(e)}")
            return {}
    
    def _generate_recommendations(self, problematic_domains: list, 
                                slow_paths: list) -> list:
        """生成优化建议"""
        recommendations = []
        
        if problematic_domains:
            recommendations.append({
                "type": "domain_optimization",
                "message": f"发现 {len(problematic_domains)} 个问题域名，建议针对这些域名优化爬虫策略",
                "domains": [d["domain"] for d in problematic_domains[:3]]
            })
        
        if slow_paths:
            recommendations.append({
                "type": "path_optimization", 
                "message": f"发现 {len(slow_paths)} 个耗时较长的执行路径，建议优化或缓存",
                "paths": [p["path"] for p in slow_paths[:2]]
            })
        
        if not problematic_domains and not slow_paths:
            recommendations.append({
                "type": "general",
                "message": "当前系统运行良好，建议继续监控性能指标"
            })
        
        return recommendations
    
    async def cleanup_old_logs(self, days_to_keep: int = 30) -> int:
        """清理旧日志记录"""
        try:
            with get_db_session_scope() as session:
                cleanup_query = """
                    DELETE FROM task_logs 
                    WHERE start_time < NOW() - INTERVAL '%s days'
                """ % days_to_keep
                
                result = session.execute(text(cleanup_query))
                deleted_count = result.rowcount
                
                session.commit()
                
                self.logger.info(f"清理了 {deleted_count} 条旧日志记录")
                return deleted_count
                
        except Exception as e:
            self.logger.error(f"清理旧日志失败: {str(e)}")
            return 0

# 全局任务日志记录器实例
task_logger = TaskLogger()