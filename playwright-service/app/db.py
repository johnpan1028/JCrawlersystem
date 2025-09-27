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
        self.database_url = os.getenv('DATABASE_URL', 'postgresql://admin:secret@localhost:5432/crawler_db')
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
        """创建 pages 表"""
        create_table_query = """
        CREATE TABLE IF NOT EXISTS pages (
            id SERIAL PRIMARY KEY,
            url VARCHAR(2048) NOT NULL,
            title TEXT,
            content TEXT,
            source VARCHAR(50) NOT NULL,
            timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        async with self.pool.acquire() as connection:
            await connection.execute(create_table_query)
            logger.info("pages 表创建成功")
    
    async def insert_page(self, url: str, title: str, content: str, source: str = "playwright", timestamp: str = None) -> int:
        """插入页面数据"""
        if timestamp is None:
            from datetime import datetime
            timestamp = datetime.now().isoformat() + 'Z'
        
        insert_query = """
        INSERT INTO pages (url, title, content, source, timestamp)
        VALUES ($1, $2, $3, $4, $5)
        RETURNING id;
        """
        
        async with self.pool.acquire() as connection:
            row = await connection.fetchrow(insert_query, url, title, content, source, timestamp)
            page_id = row['id']
            logger.info(f"页面数据插入成功，ID: {page_id}")
            return page_id
    
    async def get_page_by_id(self, page_id: int) -> Optional[dict]:
        """根据 ID 获取页面数据"""
        select_query = """
        SELECT id, url, title, content, created_at
        FROM pages
        WHERE id = $1;
        """
        
        async with self.pool.acquire() as connection:
            row = await connection.fetchrow(select_query, page_id)
            if row:
                return dict(row)
            return None

# 全局数据库实例
db = Database()