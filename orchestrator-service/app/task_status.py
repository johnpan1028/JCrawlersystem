#!/usr/bin/env python3
"""
任务状态管理工具类
为orchestrator-service提供任务状态跟踪和心跳检测功能
"""

# -*- coding: utf-8 -*-
import uuid
import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum

import psycopg2
import psycopg2.extras
from psycopg2.extras import Json

# 兼容相对和绝对导入
try:
    from .database import DatabaseConnection
    from .utils import safe_str, safe_json
except ImportError:
    from database import DatabaseConnection
    from utils import safe_str, safe_json


class TaskType(Enum):
    """任务类型枚举"""
    CRAWL = "crawl"
    CLEAN = "clean"
    EXPORT = "export"


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


class TaskStep(Enum):
    """任务步骤枚举"""
    SCOUT = "scout"
    CRAWL = "crawl"  # 添加通用爬取步骤
    USE_COLLY = "use_colly"
    USE_SCRAPY = "use_scrapy"
    USE_PLAYWRIGHT = "use_playwright"
    EXTRACT = "extract"  # 添加内容提取步骤
    CLEAN = "clean"  # 添加清理步骤
    RUN_CLEANING = "run_cleaning"
    AI_CLEANUP = "ai_cleanup"  # 添加AI清理步骤
    EXPORT = "export"  # 添加导出步骤
    EXPORT_MARKDOWN = "export_markdown"
    PROCESSING = "processing"  # 添加通用处理步骤
    COMPLETED = "completed"  # 添加完成步骤


@dataclass
class TaskInfo:
    """任务信息数据类"""
    task_id: str
    url: str
    task_type: str
    status: str
    current_step: Optional[str] = None
    progress: int = 0
    total_steps: int = 0
    completed_steps: int = 0
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    last_heartbeat: Optional[datetime] = None
    heartbeat_interval: int = 30
    error_message: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None
    result_data: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            'task_id': self.task_id,
            'url': self.url,
            'task_type': self.task_type,
            'status': self.status,
            'current_step': self.current_step,
            'progress': self.progress,
            'total_steps': self.total_steps,
            'completed_steps': self.completed_steps,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'last_heartbeat': self.last_heartbeat.isoformat() if self.last_heartbeat else None,
            'heartbeat_interval': self.heartbeat_interval,
            'error_message': self.error_message,
            'error_details': self.error_details,
            'result_data': self.result_data,
            'metadata': self.metadata,
            'is_timeout': self.is_timeout()
        }

    def is_timeout(self) -> bool:
        """检查任务是否超时"""
        if not self.last_heartbeat:
            return False
        
        # 确保时区一致性
        now = datetime.now()
        if self.last_heartbeat.tzinfo is not None:
            # 如果 last_heartbeat 有时区信息，将 now 转换为 UTC
            from datetime import timezone
            now = now.replace(tzinfo=timezone.utc)
        
        timeout_threshold = now - timedelta(seconds=self.heartbeat_interval * 2)
        return self.last_heartbeat < timeout_threshold


class TaskStatusManager:
    """任务状态管理器"""
    
    def __init__(self, db_conn: Optional[DatabaseConnection] = None):
        self.db_conn = db_conn or DatabaseConnection()
        self._heartbeat_tasks = {}  # 存储心跳任务
    
    def create_task(
        self, 
        url: str, 
        task_type: str = TaskType.CRAWL.value,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        创建新任务
        
        Args:
            url: 目标URL
            task_type: 任务类型
            metadata: 任务元数据
            
        Returns:
            任务ID (UUID字符串)
        """
        try:
            task_id = str(uuid.uuid4())
            cur = self.db_conn.get_cursor()
            
            insert_sql = """
                INSERT INTO task_status (
                    task_id, url, task_type, status, progress, 
                    total_steps, completed_steps, metadata
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            cur.execute(insert_sql, [
                task_id,
                safe_str(url),
                task_type,
                TaskStatus.PENDING.value,
                0,
                0,
                0,
                Json(metadata or {})
            ])
            
            print(f"创建任务成功: {task_id}")
            return task_id
            
        except Exception as e:
            print(f"创建任务失败: {e}")
            raise
    
    def get_task(self, task_id: str) -> Optional[TaskInfo]:
        """
        获取任务信息
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务信息对象，如果不存在则返回None
        """
        try:
            cur = self.db_conn.get_cursor()
            
            select_sql = """
                SELECT task_id, url, task_type, status, current_step, progress,
                       total_steps, completed_steps, created_at, started_at,
                       updated_at, completed_at, last_heartbeat, heartbeat_interval,
                       error_message, error_details, result_data, metadata
                FROM task_status WHERE task_id = %s
            """
            
            cur.execute(select_sql, [task_id])
            row = cur.fetchone()
            
            if not row:
                return None
            
            return TaskInfo(
                task_id=str(row['task_id']),
                url=row['url'],
                task_type=row['task_type'],
                status=row['status'],
                current_step=row['current_step'],
                progress=row['progress'],
                total_steps=row['total_steps'],
                completed_steps=row['completed_steps'],
                created_at=row['created_at'],
                started_at=row['started_at'],
                updated_at=row['updated_at'],
                completed_at=row['completed_at'],
                last_heartbeat=row['last_heartbeat'],
                heartbeat_interval=row['heartbeat_interval'],
                error_message=row['error_message'],
                error_details=row['error_details'],
                result_data=row['result_data'],
                metadata=row['metadata']
            )
            
        except Exception as e:
            print(f"获取任务信息失败: {e}")
            return None
    
    def update_task_status(
        self, 
        task_id: str, 
        status: str,
        current_step: Optional[str] = None,
        progress: Optional[int] = None,
        error_message: Optional[str] = None,
        error_details: Optional[Dict[str, Any]] = None,
        result_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        更新任务状态
        
        Args:
            task_id: 任务ID
            status: 新状态
            current_step: 当前步骤
            progress: 进度百分比
            error_message: 错误信息
            error_details: 详细错误信息
            result_data: 结果数据
            
        Returns:
            更新是否成功
        """
        try:
            cur = self.db_conn.get_cursor()
            
            # 构建动态更新SQL
            update_fields = ["status = %s"]
            params = [status]
            
            if current_step is not None:
                update_fields.append("current_step = %s")
                params.append(current_step)
            
            if progress is not None:
                update_fields.append("progress = %s")
                params.append(progress)
            
            if error_message is not None:
                update_fields.append("error_message = %s")
                params.append(error_message)
            
            if error_details is not None:
                update_fields.append("error_details = %s")
                params.append(Json(error_details))
            
            if result_data is not None:
                update_fields.append("result_data = %s")
                params.append(Json(result_data))
            
            # 根据状态设置时间戳
            if status == TaskStatus.RUNNING.value:
                update_fields.append("started_at = CURRENT_TIMESTAMP")
            elif status in [TaskStatus.COMPLETED.value, TaskStatus.FAILED.value, TaskStatus.TIMEOUT.value]:
                update_fields.append("completed_at = CURRENT_TIMESTAMP")
            
            params.append(task_id)
            
            update_sql = f"""
                UPDATE task_status 
                SET {', '.join(update_fields)}
                WHERE task_id = %s
            """
            
            cur.execute(update_sql, params)
            
            if cur.rowcount > 0:
                print(f"更新任务状态成功: {task_id} -> {status}")
                return True
            else:
                print(f"任务不存在: {task_id}")
                return False
                
        except Exception as e:
            print(f"更新任务状态失败: {e}")
            return False
    
    def update_task_progress(
        self, 
        task_id: str, 
        completed_steps: int, 
        total_steps: int,
        current_step: Optional[str] = None
    ) -> bool:
        """
        更新任务进度
        
        Args:
            task_id: 任务ID
            completed_steps: 已完成步骤数
            total_steps: 总步骤数
            current_step: 当前步骤
            
        Returns:
            更新是否成功
        """
        try:
            progress = min(100, int((completed_steps / total_steps) * 100)) if total_steps > 0 else 0
            
            cur = self.db_conn.get_cursor()
            
            update_fields = [
                "completed_steps = %s",
                "total_steps = %s", 
                "progress = %s"
            ]
            params = [completed_steps, total_steps, progress]
            
            if current_step is not None:
                update_fields.append("current_step = %s")
                params.append(current_step)
            
            params.append(task_id)
            
            update_sql = f"""
                UPDATE task_status 
                SET {', '.join(update_fields)}
                WHERE task_id = %s
            """
            
            cur.execute(update_sql, params)
            
            if cur.rowcount > 0:
                print(f"更新任务进度成功: {task_id} -> {progress}%")
                return True
            else:
                print(f"任务不存在: {task_id}")
                return False
                
        except Exception as e:
            print(f"更新任务进度失败: {e}")
            return False
    
    def update_heartbeat(self, task_id: str) -> bool:
        """
        更新任务心跳时间
        
        Args:
            task_id: 任务ID
            
        Returns:
            更新是否成功
        """
        try:
            cur = self.db_conn.get_cursor()
            
            update_sql = """
                UPDATE task_status 
                SET last_heartbeat = CURRENT_TIMESTAMP
                WHERE task_id = %s
            """
            
            cur.execute(update_sql, [task_id])
            
            if cur.rowcount > 0:
                return True
            else:
                print(f"任务不存在: {task_id}")
                return False
                
        except Exception as e:
            print(f"更新心跳失败: {e}")
            return False
    
    def check_timeout_tasks(self, timeout_seconds: int = 300) -> List[str]:
        """
        检查超时任务
        
        Args:
            timeout_seconds: 超时时间（秒）
            
        Returns:
            超时任务ID列表
        """
        try:
            cur = self.db_conn.get_cursor()
            
            select_sql = """
                SELECT task_id FROM task_status 
                WHERE status = %s 
                AND last_heartbeat < (CURRENT_TIMESTAMP - INTERVAL '%s seconds')
            """
            
            cur.execute(select_sql, [TaskStatus.RUNNING.value, timeout_seconds])
            rows = cur.fetchall()
            
            timeout_task_ids = [str(row['task_id']) for row in rows]
            
            # 将超时任务标记为timeout状态
            for task_id in timeout_task_ids:
                self.update_task_status(
                    task_id, 
                    TaskStatus.TIMEOUT.value,
                    error_message="任务执行超时"
                )
            
            return timeout_task_ids
            
        except Exception as e:
            print(f"检查超时任务失败: {e}")
            return []
    
    def get_tasks_by_status(self, status: str) -> List[TaskInfo]:
        """
        根据状态获取任务列表
        
        Args:
            status: 任务状态
            
        Returns:
            任务信息列表
        """
        try:
            cur = self.db_conn.get_cursor()
            
            select_sql = """
                SELECT task_id, url, task_type, status, current_step, progress,
                       total_steps, completed_steps, created_at, started_at,
                       updated_at, completed_at, last_heartbeat, heartbeat_interval,
                       error_message, error_details, result_data, metadata
                FROM task_status WHERE status = %s
                ORDER BY created_at DESC
            """
            
            cur.execute(select_sql, [status])
            rows = cur.fetchall()
            
            tasks = []
            for row in rows:
                tasks.append(TaskInfo(
                    task_id=str(row['task_id']),
                    url=row['url'],
                    task_type=row['task_type'],
                    status=row['status'],
                    current_step=row['current_step'],
                    progress=row['progress'],
                    total_steps=row['total_steps'],
                    completed_steps=row['completed_steps'],
                    created_at=row['created_at'],
                    started_at=row['started_at'],
                    updated_at=row['updated_at'],
                    completed_at=row['completed_at'],
                    last_heartbeat=row['last_heartbeat'],
                    heartbeat_interval=row['heartbeat_interval'],
                    error_message=row['error_message'],
                    error_details=row['error_details'],
                    result_data=row['result_data'],
                    metadata=row['metadata']
                ))
            
            return tasks
            
        except Exception as e:
            print(f"获取任务列表失败: {e}")
            return []
    
    def delete_task(self, task_id: str) -> bool:
        """
        删除任务
        
        Args:
            task_id: 任务ID
            
        Returns:
            删除是否成功
        """
        try:
            cur = self.db_conn.get_cursor()
            
            delete_sql = "DELETE FROM task_status WHERE task_id = %s"
            cur.execute(delete_sql, [task_id])
            
            if cur.rowcount > 0:
                print(f"删除任务成功: {task_id}")
                return True
            else:
                print(f"任务不存在: {task_id}")
                return False
                
        except Exception as e:
            print(f"删除任务失败: {e}")
            return False
    
    async def start_heartbeat_monitor(self, check_interval: int = 60):
        """
        启动心跳监控任务
        
        Args:
            check_interval: 检查间隔（秒）
        """
        while True:
            try:
                timeout_tasks = self.check_timeout_tasks()
                if timeout_tasks:
                    print(f"发现 {len(timeout_tasks)} 个超时任务: {timeout_tasks}")
                
                await asyncio.sleep(check_interval)
                
            except Exception as e:
                print(f"心跳监控异常: {e}")
                await asyncio.sleep(check_interval)


# 全局任务状态管理器实例
_task_manager = None

def get_task_manager() -> TaskStatusManager:
    """获取全局任务状态管理器实例"""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskStatusManager()
    return _task_manager


# 便捷函数
def create_task(url: str, task_type: str = TaskType.CRAWL.value, metadata: Optional[Dict[str, Any]] = None) -> str:
    """创建任务的便捷函数"""
    return get_task_manager().create_task(url, task_type, metadata)

def get_task(task_id: str) -> Optional[TaskInfo]:
    """获取任务的便捷函数"""
    return get_task_manager().get_task(task_id)

def update_task_status(task_id: str, status: str, **kwargs) -> bool:
    """更新任务状态的便捷函数"""
    return get_task_manager().update_task_status(task_id, status, **kwargs)

def update_task_progress(task_id: str, completed_steps: int, total_steps: int, current_step: Optional[str] = None) -> bool:
    """更新任务进度的便捷函数"""
    return get_task_manager().update_task_progress(task_id, completed_steps, total_steps, current_step)

def update_heartbeat(task_id: str) -> bool:
    """更新心跳的便捷函数"""
    return get_task_manager().update_heartbeat(task_id)