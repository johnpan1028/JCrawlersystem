#!/usr/bin/env python3
"""
数据库连接模块
为orchestrator-service提供数据库连接和操作功能
"""

# -*- coding: utf-8 -*-
import os
import json
import time
from dataclasses import dataclass
from typing import Optional, Dict, Any, List

import psycopg2
import psycopg2.extras
from psycopg2.extras import Json

from psycopg2 import sql
from psycopg2.extras import execute_values
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# 新增导入
# 兼容相对和绝对导入
try:
    from .utils import safe_str, safe_json, safe_tags
except ImportError:
    from utils import safe_str, safe_json, safe_tags

@dataclass
class RawPage:
    url: str
    content: str
    headers: Dict[str, Any]
    status_code: int
    fetched_at: float
    source: str

@dataclass
class CleanPage:
    url: str
    clean_text: str
    metadata: Dict[str, Any]
    tags: List[str]
    summarized: str
    quality_score: float
    processed_at: float
    source: str

@dataclass
class DedupRecord:
    url: str
    hash_value: str
    created_at: float
    source: str

class DatabaseConnection:
    def __init__(self):
        self.conn = None
        self._engine = None
        self._session_factory = None
        self.connect()
        self.initialize_tables()

    def connect(self):
        try:
            self.conn = psycopg2.connect(
                dbname=os.getenv("POSTGRES_DB", "crawler_db"),
                user=os.getenv("POSTGRES_USER", "admin"),
                password=os.getenv("POSTGRES_PASSWORD", "secret"),
                host=os.getenv("POSTGRES_HOST", "localhost"),
                port=int(os.getenv("POSTGRES_PORT", "5432"))
            )
            self.conn.autocommit = True
        except Exception as e:
            print(f"数据库连接失败: {e}")
            self.conn = None

    def initialize_tables(self):
        """初始化数据库表，执行迁移文件"""
        if self.conn is None:
            print("数据库连接不可用，跳过表初始化")
            return
        
        try:
            import os
            migrations_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'migrations')
            
            # 按顺序执行迁移文件
            migration_files = [
                '001_create_task_logs.sql',
                '002_create_task_status.sql'
            ]
            
            for migration_file in migration_files:
                migration_path = os.path.join(migrations_dir, migration_file)
                if os.path.exists(migration_path):
                    try:
                        with open(migration_path, 'r', encoding='utf-8') as f:
                            migration_sql = f.read()
                        
                        with self.conn.cursor() as cur:
                            cur.execute(migration_sql)
                        print(f"成功执行迁移: {migration_file}")
                    except Exception as e:
                        print(f"执行迁移 {migration_file} 失败: {e}")
                else:
                    print(f"迁移文件不存在: {migration_path}")
                    
        except Exception as e:
            print(f"初始化数据库表失败: {e}")

    # SQLAlchemy engine for tests/mocks
    @property
    def engine(self):
        if self._engine is None:
            database_url = os.getenv(
                "DATABASE_URL",
                f"postgresql+psycopg2://{os.getenv('POSTGRES_USER','admin')}:{os.getenv('POSTGRES_PASSWORD','secret')}@{os.getenv('POSTGRES_HOST','localhost')}:{os.getenv('POSTGRES_PORT','5432')}/{os.getenv('POSTGRES_DB','crawler_db')}?sslmode=disable"
            )
            try:
                self._engine = create_engine(database_url, future=True)
            except Exception as e:
                # Provide a dummy engine using SQLite in-memory for tests when PG not available
                print(f"创建SQLAlchemy引擎失败，使用内存引擎回退: {e}")
                self._engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
        return self._engine

    @property
    def session_factory(self):
        if self._session_factory is None:
            self._session_factory = sessionmaker(bind=self.engine, future=True)
        return self._session_factory

    def get_cursor(self):
        if self.conn is None:
            self.connect()
        return self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

class DatabaseOperations:
    def __init__(self, db_conn: DatabaseConnection):
        self.db_conn = db_conn

    def save_raw_page(self, page: RawPage):
        """保存原始页面，统一进行UTF-8安全清洗。"""
        try:
            cur = self.db_conn.get_cursor()
            cleaned_url = safe_str(page.url)
            cleaned_content = safe_str(page.content)
            cleaned_headers = safe_json(page.headers)
            cleaned_source = safe_str(page.source)
            status_str = 'completed' if 200 <= int(page.status_code) < 400 else 'failed'

            insert_sql = sql.SQL(
                """
                INSERT INTO raw_pages (url, content_raw, page_metadata, status, fetched_at, source)
                VALUES (%s, %s, %s, %s, to_timestamp(%s), %s)
                ON CONFLICT (url, source) DO UPDATE SET
                    content_raw = EXCLUDED.content_raw,
                    page_metadata = EXCLUDED.page_metadata,
                    status = EXCLUDED.status,
                    fetched_at = EXCLUDED.fetched_at,
                    source = EXCLUDED.source
                """
            )
            cur.execute(
                insert_sql,
                [
                    cleaned_url,
                    cleaned_content,
                    Json(cleaned_headers),
                    status_str,
                    float(page.fetched_at),
                    cleaned_source,
                ],
            )
        except Exception as e:
            print(f"保存原始页面失败: {e}")
            raise

    def save_clean_page(self, page: CleanPage):
        """保存清洗后的页面，统一进行UTF-8安全清洗与裁剪。"""
        try:
            cur = self.db_conn.get_cursor()
            cleaned_url = safe_str(page.url)
            cleaned_text = safe_str(page.clean_text)
            cleaned_metadata = safe_json(page.metadata)
            cleaned_tags = safe_tags(page.tags)
            cleaned_summary = safe_str(page.summarized)
            cleaned_source = safe_str(page.source)

            insert_sql = sql.SQL(
                """
                INSERT INTO clean_pages (url, clean_text, metadata, tags, summarized, quality_score, processed_at, source)
                VALUES (%s, %s, %s, %s, %s, %s, to_timestamp(%s), %s)
                ON CONFLICT (url) DO UPDATE SET
                    clean_text = EXCLUDED.clean_text,
                    metadata = EXCLUDED.metadata,
                    tags = EXCLUDED.tags,
                    summarized = EXCLUDED.summarized,
                    quality_score = EXCLUDED.quality_score,
                    processed_at = EXCLUDED.processed_at,
                    source = EXCLUDED.source
                """
            )
            cur.execute(
                insert_sql,
                [
                    cleaned_url,
                    cleaned_text,
                    Json(cleaned_metadata),
                    cleaned_tags,
                    float(page.quality_score),
                    cleaned_summary,
                    float(page.processed_at),
                    cleaned_source,
                ],
            )
        except Exception as e:
            print(f"保存清洗页面失败: {e}")
            raise

    def save_dedup_record(self, record: DedupRecord):
        try:
            cur = self.db_conn.get_cursor()
            insert_sql = sql.SQL(
                """
                INSERT INTO dedup_records (url, hash_value, created_at, source)
                VALUES (%s, %s, to_timestamp(%s), %s)
                ON CONFLICT (url) DO UPDATE SET
                    hash_value = EXCLUDED.hash_value,
                    created_at = EXCLUDED.created_at,
                    source = EXCLUDED.source
                """
            )
            cur.execute(
                insert_sql,
                [
                    safe_str(record.url),
                    safe_str(record.hash_value),
                    float(record.created_at),
                    safe_str(record.source),
                ],
            )
        except Exception as e:
            print(f"保存去重记录失败: {e}")
            raise

    # 读取相关方法保持不变，必要时可在返回时做safe_json清洗
    def get_raw_page_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        try:
            cur = self.db_conn.get_cursor()
            cur.execute("SELECT * FROM raw_pages WHERE url = %s", [safe_str(url)])
            row = cur.fetchone()
            return row
        except Exception as e:
            print(f"读取原始页面失败: {e}")
            return None

    def get_page_count_by_source(self, source: str) -> int:
        try:
            cur = self.db_conn.get_cursor()
            cur.execute("SELECT COUNT(*) AS cnt FROM raw_pages WHERE source = %s", [safe_str(source)])
            row = cur.fetchone()
            return int(row["cnt"]) if row else 0
        except Exception as e:
            print(f"统计页面数量失败: {e}")
            return 0

    def get_recent_pages(self, limit: int = 50) -> List[Dict[str, Any]]:
        try:
            cur = self.db_conn.get_cursor()
            cur.execute("SELECT * FROM raw_pages ORDER BY fetched_at DESC LIMIT %s", [int(limit)])
            rows = cur.fetchall()
            return rows
        except Exception as e:
            print(f"读取最近页面失败: {e}")
            return []

# 全局实例
_db_conn = DatabaseConnection()
db_ops = DatabaseOperations(_db_conn)

# 兼容 SQLAlchemy 风格的 Session 上下文管理器，支持 text(:param) 参数写法
import re
from contextlib import contextmanager

class _SessionAdapter:
    def __init__(self, conn):
        self.conn = conn
        self.cursor = None
    
    def execute(self, query, params=None):
        # 支持 sqlalchemy.text 对象或原始字符串
        sql_str = getattr(query, 'text', query)
        # 将 :param 占位符转换为 psycopg2 命名占位符 %(param)s，并避免匹配到 PostgreSQL 的 ::type 语法
        sql_converted = re.sub(r'(?<!:):([a-zA-Z_][a-zA-Z0-9_]*)', r'%(/\1)s', sql_str)
        # 修正中间的转义，最终得到 %(name)s 形式
        sql_converted = re.sub(r'%\(/([a-zA-Z_][a-zA-Z0-9_]*)\)s', lambda m: '%(' + m.group(1) + ')s', sql_converted)
        
        # 获取游标并执行
        if self.conn is None:
            raise RuntimeError("数据库连接不可用")
        self.cursor = self.conn.cursor()
        self.cursor.execute(sql_converted, params or {})
        return self
    
    def fetchone(self):
        return self.cursor.fetchone() if self.cursor else None
    
    def fetchall(self):
        return self.cursor.fetchall() if self.cursor else []
    
    @property
    def rowcount(self):
        return self.cursor.rowcount if self.cursor else 0
    
    def commit(self):
        if self.conn:
            try:
                self.conn.commit()
            except Exception:
                pass
        return None

@contextmanager
def get_db_session_scope():
    """提供一个与 SQLAlchemy Session 相似的会话上下文管理器。
    - 支持 execute(text_sql, params) 调用形式
    - 提供 fetchone/fetchall/rowcount/commit
    """
    if _db_conn.conn is None:
        _db_conn.connect()
    adapter = _SessionAdapter(_db_conn.conn)
    try:
        yield adapter
    finally:
        try:
            if adapter.cursor and not adapter.cursor.closed:
                adapter.cursor.close()
        except Exception:
            pass

def get_db_session():
    """兼容旧测试的别名，返回与 get_db_session_scope 相同的上下文管理器。"""
    return get_db_session_scope()

def test_db_connection() -> bool:
    """简单的数据库健康检查，使用原生 psycopg2 连接执行 SELECT 1。
    如果无法连接或执行失败，返回 False；成功返回 True。
    """
    try:
        # 确保已尝试连接
        if _db_conn.conn is None:
            _db_conn.connect()
        if _db_conn.conn is None:
            return False
        with _db_conn.conn.cursor() as cur:
            cur.execute("SELECT 1;")
            cur.fetchone()
        return True
    except Exception:
        return False