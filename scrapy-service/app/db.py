import asyncpg
import os
import re
import logging
from typing import Optional
from datetime import datetime

from models import Page

logger = logging.getLogger(__name__)

# 数据库连接池
pool: Optional[asyncpg.Pool] = None

async def init_db():
    """初始化数据库连接池"""
    global pool
    
    database_url = os.getenv("DATABASE_URL", "postgresql://admin:secret@localhost:5432/crawler_db")
    
    try:
        db_url = database_url
        connect_kwargs = {}
        if 'sslmode=disable' in db_url or 'ssl=false' in db_url:
            connect_kwargs['ssl'] = False
            db_url = re.sub(r'\?sslmode=disable', '', db_url)
            db_url = re.sub(r'\?ssl=false', '', db_url)
        pool = await asyncpg.create_pool(
            db_url,
            min_size=1,
            max_size=10,
            command_timeout=60,
            **connect_kwargs
        )
        logger.info("Database connection pool created successfully")
    except Exception as e:
        logger.warning(f"Failed to create database connection pool: {e}")
        pool = None

async def close_db():
    """关闭数据库连接池"""
    global pool
    if pool:
        await pool.close()
        logger.info("Database connection pool closed")

async def create_tables():
    """创建数据库表"""
    if not pool:
        logger.warning("Database not connected, skipping table creation")
        return
    
    # 创建pages表，与Colly服务保持一致
    create_table_query = """
    CREATE TABLE IF NOT EXISTS pages (
        id SERIAL PRIMARY KEY,
        url VARCHAR(2048) NOT NULL,
        title TEXT,
        content TEXT,
        source VARCHAR(50) NOT NULL,
        timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );
    """
    
    # 创建索引
    index_queries = [
        "CREATE INDEX IF NOT EXISTS idx_pages_url ON pages(url);",
        "CREATE INDEX IF NOT EXISTS idx_pages_timestamp ON pages(timestamp);",
        "CREATE INDEX IF NOT EXISTS idx_pages_source ON pages(source);"
    ]
    
    try:
        async with pool.acquire() as conn:
            # 创建表
            await conn.execute(create_table_query)
            
            # 创建索引
            for query in index_queries:
                await conn.execute(query)
                
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create tables: {e}")
        raise

async def save_page(page_data: dict) -> bool:
    """保存页面数据到数据库"""
    if not pool:
        logger.warning("Database not connected, skipping save")
        return False
    
    query = """
        INSERT INTO pages (url, title, content, source, timestamp)
        VALUES ($1, $2, $3, $4, $5)
    """
    
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                query,
                page_data["url"],
                page_data["title"],
                page_data["content"],
                page_data["source"],
                page_data["timestamp"]
            )
        logger.info(f"Page saved successfully: {page_data['url']}")
        return True
    except Exception as e:
        logger.error(f"Failed to save page {page_data['url']}: {e}")
        return False

async def get_page_by_url(url: str) -> Optional[Page]:
    """根据URL获取页面数据"""
    if not pool:
        logger.warning("Database not connected")
        return None
    
    query = """
        SELECT id, url, title, content, source, timestamp, created_at
        FROM pages
        WHERE url = $1
        ORDER BY created_at DESC
        LIMIT 1
    """
    
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(query, url)
            
            if row:
                return Page(
                    id=row["id"],
                    url=row["url"],
                    title=row["title"],
                    content=row["content"],
                    source=row["source"],
                    timestamp=row["timestamp"],
                    created_at=row["created_at"]
                )
    except Exception as e:
        logger.error(f"Failed to get page by URL {url}: {e}")
    
    return None