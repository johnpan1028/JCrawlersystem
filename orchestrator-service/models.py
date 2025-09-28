# -*- coding: utf-8 -*-
"""
JCrawlersystem SQLAlchemy ORM Models
数据库模型定义文件

包含以下模型:
- RawPage: 原始爬虫数据
- CleanPage: 清理后的数据
- DedupRecord: 去重检测记录
"""

from datetime import datetime
from typing import List, Optional
import uuid
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, BigInteger, 
    Numeric, ForeignKey, CheckConstraint, UniqueConstraint,
    ARRAY, JSON
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import relationship, Session
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import JSONB, ARRAY, BIGINT, UUID
from sqlalchemy import TIMESTAMP

# 创建基类
Base = declarative_base()


class RawPage(Base):
    """
    原始爬虫数据模型
    
    存储从各个爬虫服务获取的原始页面数据
    """
    __tablename__ = 'raw_pages'
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 基本信息
    url = Column(Text, nullable=False, comment='页面URL')
    title = Column(Text, comment='页面标题')
    content_raw = Column(Text, comment='原始页面内容')
    
    # 来源信息
    source = Column(
        String(50), 
        nullable=False, 
        comment='数据来源: colly/scrapy/crawlee/playwright'
    )
    
    # 时间戳
    fetched_at = Column(
        TIMESTAMP(timezone=True), 
        default=func.now(), 
        comment='抓取时间'
    )
    
    # 去重相关
    simhash = Column(BigInteger, comment='用于去重的simhash值')
    
    # 元数据和状态
    page_metadata = Column(JSONB, default={}, comment='额外的元数据信息')
    status = Column(
        String(20), 
        default='pending', 
        comment='处理状态: pending/processing/completed/failed'
    )
    
    # 约束
    __table_args__ = (
        UniqueConstraint('url', 'source', name='uk_raw_pages_url_source'),
        CheckConstraint(
            "source IN ('colly', 'scrapy', 'crawlee', 'playwright')",
            name='ck_raw_pages_source'
        ),
        CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name='ck_raw_pages_status'
        ),
    )
    
    # 关联关系
    clean_page = relationship(
        "CleanPage", 
        back_populates="raw_page", 
        uselist=False,  # 一对一关系
        cascade="all, delete-orphan"
    )
    
    dedup_records = relationship(
        "DedupRecord", 
        back_populates="raw_page",
        foreign_keys="DedupRecord.raw_page_id",
        cascade="all, delete-orphan"
    )
    
    duplicate_records = relationship(
        "DedupRecord",
        back_populates="duplicate_page",
        foreign_keys="DedupRecord.duplicate_of"
    )
    
    def __repr__(self) -> str:
        return (
            f"<RawPage(id={self.id}, url='{self.url[:50]}...', "
            f"source='{self.source}', status='{self.status}')>"
        )
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'id': self.id,
            'url': self.url,
            'title': self.title,
            'content_raw': self.content_raw,
            'source': self.source,
            'fetched_at': self.fetched_at.isoformat() if self.fetched_at else None,
            'simhash': self.simhash,
            'metadata': self.metadata,
            'status': self.status
        }


class CleanPage(Base):
    """
    清理后的数据模型
    
    存储经过内容提取、噪声过滤等处理后的清洁数据
    """
    __tablename__ = 'clean_pages'
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 外键关联
    raw_page_id = Column(
        Integer, 
        ForeignKey('raw_pages.id', ondelete='CASCADE'), 
        nullable=False,
        comment='关联的原始页面ID'
    )
    
    # 清理后的内容
    content_clean = Column(Text, comment='清理后的页面内容')
    summary = Column(Text, comment='内容摘要')
    
    # 分类和结构化数据
    tags = Column(ARRAY(String), default=[], comment='分类标签数组')
    fields = Column(JSONB, default={}, comment='结构化字段(author, price, publish_time等)')
    
    # 时间戳和质量评分
    cleaned_at = Column(
        TIMESTAMP(timezone=True), 
        default=func.now(), 
        comment='清理时间'
    )
    quality_score = Column(
        Numeric(3, 2), 
        default=0.0, 
        comment='内容质量评分(0.0-1.0)'
    )
    
    # 约束
    __table_args__ = (
        UniqueConstraint('raw_page_id', name='uk_clean_pages_raw_page_id'),
        CheckConstraint(
            'quality_score >= 0.0 AND quality_score <= 1.0',
            name='ck_clean_pages_quality_score'
        ),
    )
    
    # 关联关系
    raw_page = relationship(
        "RawPage", 
        back_populates="clean_page"
    )
    
    def __repr__(self) -> str:
        return (
            f"<CleanPage(id={self.id}, raw_page_id={self.raw_page_id}, "
            f"quality_score={self.quality_score}, tags={len(self.tags or [])})>"
        )
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'id': self.id,
            'raw_page_id': self.raw_page_id,
            'content_clean': self.content_clean,
            'summary': self.summary,
            'tags': self.tags,
            'fields': self.fields,
            'cleaned_at': self.cleaned_at.isoformat() if self.cleaned_at else None,
            'quality_score': float(self.quality_score) if self.quality_score else 0.0
        }


class DedupRecord(Base):
    """
    去重检测记录模型
    
    记录页面去重检测的结果和相似度信息
    """
    __tablename__ = 'dedup_records'
    
    # 主键
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # 外键关联
    raw_page_id = Column(
        Integer, 
        ForeignKey('raw_pages.id', ondelete='CASCADE'), 
        nullable=False,
        comment='被检测的页面ID'
    )
    
    duplicate_of = Column(
        Integer, 
        ForeignKey('raw_pages.id', ondelete='SET NULL'), 
        nullable=True,
        comment='重复的原始页面ID'
    )
    
    # 相似度信息
    similarity_score = Column(
        Numeric(5, 4), 
        default=0.0000, 
        comment='相似度评分(0.0000-1.0000)'
    )
    
    detection_method = Column(
        String(20), 
        default='simhash', 
        comment='检测方法: simhash/content_hash/url_pattern/manual'
    )
    
    # 时间戳
    detected_at = Column(
        TIMESTAMP(timezone=True), 
        default=func.now(), 
        comment='检测时间'
    )
    
    # 约束
    __table_args__ = (
        CheckConstraint(
            'similarity_score >= 0.0000 AND similarity_score <= 1.0000',
            name='ck_dedup_records_similarity_score'
        ),
        CheckConstraint(
            "detection_method IN ('simhash', 'content_hash', 'url_pattern', 'manual')",
            name='ck_dedup_records_detection_method'
        ),
    )
    
    # 关联关系
    raw_page = relationship(
        "RawPage", 
        back_populates="dedup_records",
        foreign_keys=[raw_page_id]
    )
    
    duplicate_page = relationship(
        "RawPage", 
        back_populates="duplicate_records",
        foreign_keys=[duplicate_of]
    )
    
    def __repr__(self) -> str:
        return (
            f"<DedupRecord(id={self.id}, raw_page_id={self.raw_page_id}, "
            f"duplicate_of={self.duplicate_of}, similarity={self.similarity_score})>"
        )
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'id': self.id,
            'raw_page_id': self.raw_page_id,
            'duplicate_of': self.duplicate_of,
            'similarity_score': float(self.similarity_score) if self.similarity_score else 0.0,
            'detection_method': self.detection_method,
            'detected_at': self.detected_at.isoformat() if self.detected_at else None
        }


# ========================================
# 辅助函数和查询方法
# ========================================
}


class TaskStatus(Base):
    """
    任务状态跟踪模型
    
    用于跟踪爬虫任务的执行状态和心跳检测
    """
    __tablename__ = 'task_status'
    
    # 主键 - 使用 UUID 作为任务ID
    task_id = Column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4,
        comment='任务唯一标识符'
    )
    
    # 任务基本信息
    url = Column(Text, nullable=False, comment='目标URL')
    task_type = Column(
        String(50), 
        nullable=False, 
        default='crawl',
        comment='任务类型: crawl/clean/export'
    )
    
    # 状态信息
    status = Column(
        String(20), 
        nullable=False, 
        default='pending',
        comment='任务状态: pending/running/completed/failed/timeout'
    )
    
    current_step = Column(
        String(50),
        comment='当前执行步骤: scout/use_colly/use_scrapy/use_playwright/run_cleaning/export_markdown'
    )
    
    # 进度信息
    progress = Column(
        Integer, 
        default=0, 
        comment='任务进度百分比 (0-100)'
    )
    
    total_steps = Column(
        Integer, 
        default=0, 
        comment='总步骤数'
    )
    
    completed_steps = Column(
        Integer, 
        default=0, 
        comment='已完成步骤数'
    )
    
    # 时间戳
    created_at = Column(
        TIMESTAMP(timezone=True), 
        default=func.now(), 
        nullable=False,
        comment='任务创建时间'
    )
    
    started_at = Column(
        TIMESTAMP(timezone=True),
        comment='任务开始执行时间'
    )
    
    updated_at = Column(
        TIMESTAMP(timezone=True), 
        default=func.now(), 
        onupdate=func.now(),
        nullable=False,
        comment='最后更新时间'
    )
    
    completed_at = Column(
        TIMESTAMP(timezone=True),
        comment='任务完成时间'
    )
    
    # 心跳检测
    last_heartbeat = Column(
        TIMESTAMP(timezone=True), 
        default=func.now(),
        nullable=False,
        comment='最后心跳时间'
    )
    
    heartbeat_interval = Column(
        Integer, 
        default=30, 
        comment='心跳间隔(秒)'
    )
    
    # 错误信息
    error_message = Column(Text, comment='错误信息')
    error_details = Column(JSONB, comment='详细错误信息')
    
    # 任务结果和元数据
    result_data = Column(JSONB, comment='任务执行结果数据')
    metadata = Column(JSONB, default={}, comment='任务元数据')
    
    # 约束
    __table_args__ = (
        CheckConstraint(
            "task_type IN ('crawl', 'clean', 'export')",
            name='ck_task_status_task_type'
        ),
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'timeout')",
            name='ck_task_status_status'
        ),
        CheckConstraint(
            "current_step IN ('scout', 'use_colly', 'use_scrapy', 'use_playwright', 'run_cleaning', 'export_markdown')",
            name='ck_task_status_current_step'
        ),
        CheckConstraint(
            "progress >= 0 AND progress <= 100",
            name='ck_task_status_progress'
        ),
        CheckConstraint(
            "completed_steps >= 0",
            name='ck_task_status_completed_steps'
        ),
        CheckConstraint(
            "total_steps >= 0",
            name='ck_task_status_total_steps'
        ),
        CheckConstraint(
            "heartbeat_interval > 0",
            name='ck_task_status_heartbeat_interval'
        ),
    )
    
    def __repr__(self) -> str:
        return (
            f"<TaskStatus(task_id={self.task_id}, url='{self.url[:50]}...', "
            f"status='{self.status}', current_step='{self.current_step}', "
            f"progress={self.progress}%)>"
        )
    
    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            'task_id': str(self.task_id),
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
            'metadata': self.metadata
        }
    
    def is_timeout(self, timeout_seconds: int = 300) -> bool:
        """检查任务是否超时"""
        if not self.last_heartbeat:
            return True
        
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        time_diff = (now - self.last_heartbeat.replace(tzinfo=timezone.utc)).total_seconds()
        return time_diff > timeout_seconds
    
    def update_heartbeat(self):
        """更新心跳时间"""
        self.last_heartbeat = func.now()
    
    def calculate_progress(self) -> int:
        """根据已完成步骤计算进度百分比"""
        if self.total_steps <= 0:
            return 0
        return min(100, int((self.completed_steps / self.total_steps) * 100))


class DatabaseQueries:
    """
    数据库查询辅助类
    
    提供常用的数据库查询方法
    """
    
    @staticmethod
    def get_raw_page_by_url(session: Session, url: str, source: str) -> Optional[RawPage]:
        """根据URL和来源获取原始页面"""
        return session.query(RawPage).filter(
            RawPage.url == url,
            RawPage.source == source
        ).first()
    
    @staticmethod
    def get_pages_by_status(session: Session, status: str) -> List[RawPage]:
        """根据状态获取页面列表"""
        return session.query(RawPage).filter(
            RawPage.status == status
        ).all()
    
    @staticmethod
    def get_duplicates_by_simhash(session: Session, simhash: int, threshold: float = 0.8) -> List[DedupRecord]:
        """根据simhash查找可能的重复页面"""
        return session.query(DedupRecord).filter(
            DedupRecord.similarity_score >= threshold
        ).join(RawPage).filter(
            RawPage.simhash == simhash
        ).all()
    
    @staticmethod
    def get_clean_pages_with_tags(session: Session, tags: List[str]) -> List[CleanPage]:
        """根据标签获取清理后的页面"""
        return session.query(CleanPage).filter(
            CleanPage.tags.op('&&')(tags)  # PostgreSQL数组重叠操作符
        ).all()
    
    @staticmethod
    def get_statistics(session: Session) -> dict:
        """获取数据库统计信息"""
        raw_count = session.query(RawPage).count()
        clean_count = session.query(CleanPage).count()
        dedup_count = session.query(DedupRecord).count()
        
        # 按来源统计
        source_stats = session.query(
            RawPage.source,
            func.count(RawPage.id).label('count')
        ).group_by(RawPage.source).all()
        
        return {
            'total_raw_pages': raw_count,
            'total_clean_pages': clean_count,
            'total_dedup_records': dedup_count,
            'source_distribution': {source: count for source, count in source_stats},
            'processing_rate': round(clean_count / raw_count * 100, 2) if raw_count > 0 else 0
        }


# 导出所有模型
__all__ = [
    'Base',
    'RawPage', 
    'CleanPage', 
    'DedupRecord',
    'TaskStatus',
    'DatabaseQueries'
]