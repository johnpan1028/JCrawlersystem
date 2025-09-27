#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JCrawlersystem 数据库初始化脚本

功能:
1. 创建数据库连接
2. 初始化数据库表结构
3. 提供Session工厂
4. 数据库连接池管理

使用方法:
    python init_db.py  # 直接运行初始化
    
    # 或在代码中导入使用
    from init_db import get_session, engine
"""

import os
import sys
import logging
from typing import Optional, Generator
from contextlib import contextmanager

from sqlalchemy import (
    create_engine, 
    Engine, 
    text,
    event
)
from sqlalchemy.orm import (
    sessionmaker, 
    Session,
    scoped_session
)
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import SQLAlchemyError, OperationalError

# 导入模型
try:
    from models import Base, RawPage, CleanPage, DedupRecord
except ImportError:
    # 如果在database目录外运行，尝试添加路径
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from models import Base, RawPage, CleanPage, DedupRecord

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ========================================
# 数据库配置
# ========================================

class DatabaseConfig:
    """
    数据库配置类
    """
    
    def __init__(self):
        # 从环境变量获取数据库URL
        self.database_url = self._get_database_url()
        
        # 连接池配置
        self.pool_size = int(os.getenv('DB_POOL_SIZE', '10'))
        self.max_overflow = int(os.getenv('DB_MAX_OVERFLOW', '20'))
        self.pool_timeout = int(os.getenv('DB_POOL_TIMEOUT', '30'))
        self.pool_recycle = int(os.getenv('DB_POOL_RECYCLE', '3600'))
        
        # 连接配置
        self.echo = os.getenv('DB_ECHO', 'false').lower() == 'true'
        self.echo_pool = os.getenv('DB_ECHO_POOL', 'false').lower() == 'true'
    
    def _get_database_url(self) -> str:
        """
        获取数据库连接URL
        
        优先级:
        1. DATABASE_URL 环境变量
        2. 分别的数据库配置环境变量
        3. 默认本地配置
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
    
    def get_engine_kwargs(self) -> dict:
        """
        获取SQLAlchemy引擎参数
        """
        return {
            'poolclass': QueuePool,
            'pool_size': self.pool_size,
            'max_overflow': self.max_overflow,
            'pool_timeout': self.pool_timeout,
            'pool_recycle': self.pool_recycle,
            'echo': self.echo,
            'echo_pool': self.echo_pool,
            'connect_args': {
                'connect_timeout': 10,
                'application_name': 'JCrawlersystem'
            }
        }


# ========================================
# 数据库管理类
# ========================================

class DatabaseManager:
    """
    数据库管理器
    
    负责数据库连接、初始化和会话管理
    """
    
    def __init__(self, config: Optional[DatabaseConfig] = None):
        self.config = config or DatabaseConfig()
        self._engine: Optional[Engine] = None
        self._session_factory: Optional[sessionmaker] = None
        self._scoped_session: Optional[scoped_session] = None
    
    @property
    def engine(self) -> Engine:
        """
        获取数据库引擎（懒加载）
        """
        if self._engine is None:
            self._engine = self._create_engine()
        return self._engine
    
    @property
    def session_factory(self) -> sessionmaker:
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
    
    @property
    def scoped_session_factory(self) -> scoped_session:
        """
        获取线程安全的Session工厂（懒加载）
        """
        if self._scoped_session is None:
            self._scoped_session = scoped_session(self.session_factory)
        return self._scoped_session
    
    def _create_engine(self) -> Engine:
        """
        创建数据库引擎
        """
        logger.info(f"Creating database engine for: {self._mask_password(self.config.database_url)}")
        
        engine = create_engine(
            self.config.database_url,
            **self.config.get_engine_kwargs()
        )
        
        # 添加连接事件监听器
        self._setup_engine_events(engine)
        
        return engine
    
    def _setup_engine_events(self, engine: Engine) -> None:
        """
        设置引擎事件监听器
        """
        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            # PostgreSQL连接优化
            if 'postgresql' in str(engine.url):
                with dbapi_connection.cursor() as cursor:
                    cursor.execute("SET timezone TO 'UTC'")
                    cursor.execute("SET statement_timeout = '300s'")
        
        @event.listens_for(engine, "checkout")
        def receive_checkout(dbapi_connection, connection_record, connection_proxy):
            logger.debug("Connection checked out from pool")
        
        @event.listens_for(engine, "checkin")
        def receive_checkin(dbapi_connection, connection_record):
            logger.debug("Connection checked in to pool")
    
    def _mask_password(self, url: str) -> str:
        """
        隐藏URL中的密码用于日志记录
        """
        import re
        return re.sub(r'://([^:]+):([^@]+)@', r'://\1:***@', url)
    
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
    
    def create_tables(self, drop_existing: bool = False) -> bool:
        """
        创建数据库表
        
        Args:
            drop_existing: 是否删除已存在的表
        
        Returns:
            bool: 创建是否成功
        """
        try:
            if drop_existing:
                logger.warning("Dropping existing tables...")
                Base.metadata.drop_all(bind=self.engine)
            
            logger.info("Creating database tables...")
            Base.metadata.create_all(bind=self.engine)
            
            # 验证表是否创建成功
            self._verify_tables()
            
            logger.info("Database tables created successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create tables: {e}")
            return False
    
    def _verify_tables(self) -> None:
        """
        验证表是否正确创建
        """
        expected_tables = ['raw_pages', 'clean_pages', 'dedup_records']
        
        with self.engine.connect() as conn:
            result = conn.execute(text(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public'"
            ))
            existing_tables = [row[0] for row in result]
        
        missing_tables = set(expected_tables) - set(existing_tables)
        if missing_tables:
            raise Exception(f"Missing tables: {missing_tables}")
        
        logger.info(f"Verified tables: {existing_tables}")
    
    def get_session(self) -> Session:
        """
        获取新的数据库会话
        """
        return self.session_factory()
    
    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """
        提供会话上下文管理器
        
        使用方法:
            with db_manager.session_scope() as session:
                # 数据库操作
                pass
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
    
    def close(self) -> None:
        """
        关闭数据库连接
        """
        if self._scoped_session:
            self._scoped_session.remove()
        
        if self._engine:
            self._engine.dispose()
            logger.info("Database connections closed")


# ========================================
# 全局实例
# ========================================

# 创建全局数据库管理器实例
db_manager = DatabaseManager()

# 便捷访问
engine = db_manager.engine
get_session = db_manager.get_session
session_scope = db_manager.session_scope


# ========================================
# 初始化函数
# ========================================

def initialize_database(drop_existing: bool = False) -> bool:
    """
    初始化数据库
    
    Args:
        drop_existing: 是否删除已存在的表
    
    Returns:
        bool: 初始化是否成功
    """
    logger.info("Starting database initialization...")
    
    try:
        # 测试连接
        if not db_manager.test_connection():
            logger.error("Database connection failed")
            return False
        
        # 创建表
        if not db_manager.create_tables(drop_existing=drop_existing):
            logger.error("Table creation failed")
            return False
        
        # 插入示例数据（可选）
        if os.getenv('INSERT_SAMPLE_DATA', 'false').lower() == 'true':
            insert_sample_data()
        
        logger.info("Database initialization completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return False


def insert_sample_data() -> None:
    """
    插入示例数据
    """
    logger.info("Inserting sample data...")
    
    with session_scope() as session:
        # 检查是否已有数据
        if session.query(RawPage).count() > 0:
            logger.info("Sample data already exists, skipping...")
            return
        
        # 创建示例数据
        sample_pages = [
            RawPage(
                url="https://example.com/page1",
                title="Example Page 1",
                content_raw="This is the content of example page 1",
                source="colly"
            ),
            RawPage(
                url="https://example.com/page2",
                title="Example Page 2",
                content_raw="This is the content of example page 2",
                source="scrapy"
            ),
            RawPage(
                url="https://example.com/page3",
                title="Example Page 3",
                content_raw="This is the content of example page 3",
                source="crawlee"
            )
        ]
        
        session.add_all(sample_pages)
        session.flush()  # 获取ID
        
        # 创建对应的清理数据
        clean_page = CleanPage(
            raw_page_id=sample_pages[0].id,
            content_clean="Cleaned content of example page 1",
            summary="This is a summary",
            tags=["example", "test"],
            fields={"author": "Test Author", "category": "Example"}
        )
        
        session.add(clean_page)
        
        logger.info("Sample data inserted successfully")


def get_database_info() -> dict:
    """
    获取数据库信息
    """
    try:
        with session_scope() as session:
            info = {
                'database_url': db_manager._mask_password(db_manager.config.database_url),
                'connection_pool': {
                    'size': db_manager.config.pool_size,
                    'max_overflow': db_manager.config.max_overflow,
                    'timeout': db_manager.config.pool_timeout
                },
                'tables': {
                    'raw_pages': session.query(RawPage).count(),
                    'clean_pages': session.query(CleanPage).count(),
                    'dedup_records': session.query(DedupRecord).count()
                }
            }
            return info
    except Exception as e:
        logger.error(f"Failed to get database info: {e}")
        return {}


# ========================================
# 主程序入口
# ========================================

def main():
    """
    主程序入口
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='JCrawlersystem Database Initialization')
    parser.add_argument(
        '--drop', 
        action='store_true', 
        help='Drop existing tables before creating new ones'
    )
    parser.add_argument(
        '--sample-data', 
        action='store_true', 
        help='Insert sample data after initialization'
    )
    parser.add_argument(
        '--info', 
        action='store_true', 
        help='Show database information'
    )
    
    args = parser.parse_args()
    
    if args.info:
        info = get_database_info()
        print("\n=== Database Information ===")
        for key, value in info.items():
            print(f"{key}: {value}")
        return
    
    # 设置环境变量
    if args.sample_data:
        os.environ['INSERT_SAMPLE_DATA'] = 'true'
    
    # 初始化数据库
    success = initialize_database(drop_existing=args.drop)
    
    if success:
        print("\n✅ Database initialization completed successfully!")
        
        # 显示连接信息
        info = get_database_info()
        if info:
            print(f"\n📊 Database Statistics:")
            for table, count in info.get('tables', {}).items():
                print(f"  - {table}: {count} records")
    else:
        print("\n❌ Database initialization failed!")
        sys.exit(1)


if __name__ == '__main__':
    main()