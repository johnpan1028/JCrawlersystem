#!/usr/bin/env python3
"""
数据库连接模块
为orchestrator-service提供数据库连接和操作功能
"""

import os
import sys
from typing import Optional, Generator, Dict, List, Any
from contextlib import contextmanager
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session, scoped_session
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import SQLAlchemyError
import logging

# 添加database目录到Python路径
database_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'database')
sys.path.insert(0, database_path)

try:
    from models import Base, RawPage, CleanPage, DedupRecord
except ImportError as e:
    logging.error(f"Failed to import database models: {e}")
    raise

logger = logging.getLogger(__name__)

class DatabaseConnection:
    """
    数据库连接管理器
    专为orchestrator-service设计的轻量级数据库连接类
    """
    
    def __init__(self):
        self._engine = None
        self._session_factory = None
        self._database_url = self._get_database_url()
    
    def _get_database_url(self) -> str:
        """
        获取数据库连接URL
        优先使用DATABASE_URL环境变量
        """
        # 方式1: 直接使用DATABASE_URL
        database_url = os.getenv('DATABASE_URL')
        if database_url:
            return database_url
        
        # 方式2: 分别配置
        db_host = os.getenv('DB_HOST', 'localhost')
        db_port = os.getenv('DB_PORT', '5432')
        db_name = os.getenv('DB_NAME', 'jcrawler_db')
        db_user = os.getenv('DB_USER', 'postgres')
        db_password = os.getenv('DB_PASSWORD', 'postgres')
        
        return f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    
    @property
    def engine(self):
        """
        获取数据库引擎（懒加载）
        """
        if self._engine is None:
            logger.info(f"Creating database engine for orchestrator-service")
            self._engine = create_engine(
                self._database_url,
                poolclass=QueuePool,
                pool_size=5,
                max_overflow=10,
                pool_timeout=30,
                pool_recycle=3600,
                echo=False,
                connect_args={
                    'connect_timeout': 10,
                    'application_name': 'orchestrator-service'
                }
            )
        return self._engine
    
    @property
    def session_factory(self):
        """
        获取Session工厂（懒加载）
        """
        if self._session_factory is None:
            self._session_factory = sessionmaker(
                bind=self.engine,
                autocommit=False,
                autoflush=False,
                expire_on_commit=False
            )
        return self._session_factory
    
    def test_connection(self) -> bool:
        """
        测试数据库连接
        """
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text("SELECT 1"))
                result.fetchone()
            logger.info("Database connection test successful")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    def get_session(self) -> Session:
        """
        获取新的数据库会话
        """
        return self.session_factory()
    
    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """
        提供会话上下文管理器
        自动处理提交和回滚
        """
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

# 全局数据库连接实例
db_connection = DatabaseConnection()

# 便捷函数
def get_db_session() -> Session:
    """
    获取数据库会话的便捷函数
    """
    return db_connection.get_session()

def get_db_session_scope():
    """
    获取数据库会话上下文管理器的便捷函数
    """
    return db_connection.session_scope()

def test_db_connection() -> bool:
    """
    测试数据库连接的便捷函数
    """
    return db_connection.test_connection()

# 数据库操作类
class DatabaseOperations:
    """
    数据库操作类
    提供常用的数据库操作方法
    """
    
    @staticmethod
    @staticmethod
    def save_raw_page(url: str, title: str, content_raw: str, source: str, simhash: Optional[int] = None, metadata: Optional[Dict[str, Any]] = None) -> Optional[RawPage]:
        """保存原始页面内容"""
        try:
            with get_db_session_scope() as session:
                raw_page = RawPage(
                    url=url,
                    title=title,
                    content_raw=content_raw,
                    source=source,
                    simhash=simhash,
                    page_metadata=metadata or {}
                )
                session.add(raw_page)
                session.flush()  # 获取ID
                return raw_page
        except Exception as e:
            logger.error(f"Failed to save raw page: {e}")
            return None

    @staticmethod
    def save_clean_page(raw_page_id: int, content_clean: str, summary: str = '', tags: Optional[List[str]] = None, fields: Optional[Dict[str, Any]] = None, quality_score: Optional[float] = None) -> Optional[CleanPage]:
        """保存清洗后的页面内容"""
        tags = tags or []
        fields = fields or {}
        try:
            with get_db_session_scope() as session:
                clean_page = session.query(CleanPage).filter(CleanPage.raw_page_id == raw_page_id).one_or_none()
                if clean_page:
                    clean_page.content_clean = content_clean
                    clean_page.summary = summary
                    clean_page.tags = tags
                    clean_page.fields = fields
                    if quality_score is not None:
                        clean_page.quality_score = quality_score
                else:
                    clean_page = CleanPage(
                        raw_page_id=raw_page_id,
                        content_clean=content_clean,
                        summary=summary,
                        tags=tags,
                        fields=fields,
                        quality_score=quality_score if quality_score is not None else 0.0
                    )
                    session.add(clean_page)
                session.flush()
                return clean_page
        except Exception as e:
            logger.error(f"Failed to save clean page: {e}")
            return None

    @staticmethod
    def get_raw_page_by_url(url: str, source: str = None) -> Optional[RawPage]:
        """
        根据URL获取原始页面记录
        
        Args:
            url: 页面URL
            source: 可选的来源过滤
            
        Returns:
            RawPage对象或None
        """
        try:
            with get_db_session() as session:
                query = session.query(RawPage).filter(RawPage.url == url)
                if source:
                    query = query.filter(RawPage.source == source)
                return query.first()
        except Exception as e:
            logger.error(f"Error getting raw page by URL {url}: {e}")
            return None
    
    @staticmethod
    def get_page_count_by_source() -> dict:
        """
        获取各来源的页面数量统计
        
        Returns:
            字典，键为来源，值为页面数量
        """
        try:
            with get_db_session() as session:
                from sqlalchemy import func
                results = session.query(
                    RawPage.source,
                    func.count(RawPage.id).label('count')
                ).group_by(RawPage.source).all()
                
                return {source: count for source, count in results}
        except Exception as e:
            logger.error(f"Error getting page count by source: {e}")
            return {}
    
    @staticmethod
    def get_recent_pages(limit: int = 10) -> list:
        """
        获取最近的页面记录
        
        Args:
            limit: 返回的记录数量限制
            
        Returns:
            RawPage对象列表
        """
        try:
            with get_db_session() as session:
                return session.query(RawPage)\
                    .order_by(RawPage.fetched_at.desc())\
                    .limit(limit)\
                    .all()
        except Exception as e:
            logger.error(f"Error getting recent pages: {e}")
            return []

# 全局数据库操作实例
db_ops = DatabaseOperations()