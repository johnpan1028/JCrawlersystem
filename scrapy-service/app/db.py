import asyncpg
import os
import re
import logging
from typing import Optional
from datetime import datetime

from models import RawPage

logger = logging.getLogger(__name__)

# 数据库连接池
pool: Optional[asyncpg.Pool] = None

async def init_db():
    """初始化数据库连接池"""
    global pool
    
    database_url = os.getenv("DATABASE_URL", "postgresql://admin:secret@postgres:5432/crawler_db?sslmode=disable")
    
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
    
    # 使用统一的raw_pages表结构，定义在database/models.py中
    logger.info("Using existing raw_pages table structure defined in database/models.py")

async def save_raw_page(page_data: dict) -> bool:
    """保存原始页面数据到数据库"""
    if not pool:
        logger.warning("Database not connected, skipping save")
        return False
    
    query = """
        INSERT INTO raw_pages (url, title, content_raw, source, fetched_at, simhash, page_metadata, status)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
        ON CONFLICT (url, source) DO UPDATE SET
            title = EXCLUDED.title,
            content_raw = EXCLUDED.content_raw,
            fetched_at = EXCLUDED.fetched_at,
            simhash = EXCLUDED.simhash,
            page_metadata = EXCLUDED.page_metadata,
            status = EXCLUDED.status
    """
    
    try:
        async with pool.acquire() as conn:
            await conn.execute(
                query,
                page_data["url"],
                page_data["title"],
                page_data["content_raw"],
                page_data["source"],
                page_data["fetched_at"],
                page_data.get("simhash"),
                page_data.get("page_metadata", '{}'),
                page_data.get("status", 'completed')
            )
        logger.info(f"Raw page saved successfully: {page_data['url']}")
        return True
    except Exception as e:
        logger.error(f"Failed to save raw page {page_data['url']}: {e}")
        return False

async def get_raw_page_by_url(url: str) -> Optional[RawPage]:
    """根据URL获取原始页面数据"""
    if not pool:
        logger.warning("Database not connected")
        return None
    
    query = """
        SELECT id, url, title, content_raw, source, fetched_at, simhash, page_metadata, status, created_at
        FROM raw_pages
        WHERE url = $1 AND source = 'scrapy'
        ORDER BY created_at DESC
        LIMIT 1
    """
    
    try:
        async with pool.acquire() as conn:
            row = await conn.fetchrow(query, url)
            
            if row:
                return RawPage(
                    id=row["id"],
                    url=row["url"],
                    title=row["title"],
                    content_raw=row["content_raw"],
                    source=row["source"],
                    fetched_at=row["fetched_at"],
                    simhash=row["simhash"],
                    page_metadata=row["page_metadata"],
                    status=row["status"],
                    created_at=row["created_at"]
                )
    except Exception as e:
        logger.error(f"Failed to get raw page by URL {url}: {e}")
    
    return None