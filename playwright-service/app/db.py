import os
import asyncpg
import re
import aiosqlite
from typing import Optional
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
        self.sqlite_db = None
        self.database_url = os.getenv('DATABASE_URL', 'postgresql://admin:secret@postgres:5432/crawler_db?sslmode=disable')
        self.use_sqlite = os.getenv('USE_SQLITE', 'false').lower() == 'true'
        self.sqlite_path = os.getenv('SQLITE_PATH', 'crawler.db')
    
    async def connect(self):
        """建立数据库连接池"""
        try:
            if self.use_sqlite:
                self.sqlite_db = await aiosqlite.connect(self.sqlite_path)
                logger.info(f"SQLite 数据库连接成功: {self.sqlite_path}")
                await self.create_table_sqlite()
            else:
                db_url = self.database_url
                connect_kwargs = {}
                if 'sslmode=disable' in db_url or 'ssl=false' in db_url:
                    connect_kwargs['ssl'] = False
                    db_url = re.sub(r'\?sslmode=disable', '', db_url)
                    db_url = re.sub(r'\?ssl=false', '', db_url)
                self.pool = await asyncpg.create_pool(db_url, **connect_kwargs)
                logger.info("PostgreSQL 数据库连接池创建成功")
                await self.create_table()
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            raise
    
    async def disconnect(self):
        """关闭数据库连接池"""
        if self.pool:
            await self.pool.close()
            logger.info("数据库连接池已关闭")
    
    async def create_table(self):
        """使用现有的 raw_pages 表结构"""
        # 不再创建表，使用 database/models.py 中定义的 raw_pages 表结构
        logger.info("使用现有的 raw_pages 表结构，定义在 database/models.py 中")
    
    async def insert_raw_page(self, url: str, title: str, content_raw: str, page_metadata: dict = None, source: str = "playwright", fetched_at: str = None) -> int:
        """插入原始页面数据到 raw_pages 表"""
        if fetched_at is None:
            from datetime import datetime
            fetched_at = datetime.now().isoformat() + 'Z'
        
        if page_metadata is None:
            page_metadata = {"title": title}
        
        insert_query = """
        INSERT INTO raw_pages (url, content_raw, fetched_at, simhash, page_metadata, status, source)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        ON CONFLICT (url, source) DO UPDATE SET
            content_raw = EXCLUDED.content_raw,
            fetched_at = EXCLUDED.fetched_at,
            page_metadata = EXCLUDED.page_metadata,
            status = EXCLUDED.status
        RETURNING id;
        """
        
        async with self.pool.acquire() as connection:
            row = await connection.fetchrow(insert_query, url, content_raw, fetched_at, None, page_metadata, "success", source)
            page_id = row['id']
            logger.info(f"原始页面数据插入成功，ID: {page_id}")
            return page_id
    
    async def get_raw_page_by_id(self, page_id: int) -> Optional[dict]:
        """根据 ID 获取原始页面数据"""
        select_query = """
        SELECT id, url, content_raw, fetched_at, simhash, page_metadata, status, source, created_at
        FROM raw_pages
        WHERE id = $1 AND source = 'playwright';
        """
        
        async with self.pool.acquire() as connection:
            row = await connection.fetchrow(select_query, page_id)
            if row:
                return dict(row)
            return None

# 全局数据库实例
db = Database()