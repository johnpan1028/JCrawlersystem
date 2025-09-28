import os
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Optional, Dict, Any
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.database_url = os.getenv('DATABASE_URL')
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is required")
        
        self.connection = None
        self.connect()
        self.create_tables()
    
    def connect(self):
        """建立数据库连接"""
        try:
            self.connection = psycopg2.connect(
                self.database_url,
                cursor_factory=RealDictCursor,
                client_encoding='utf8'
            )
            self.connection.autocommit = True
            logger.info("Database connected successfully")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise
    
    def create_tables(self):
        """创建必要的数据表"""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS content_fingerprints (
            id SERIAL PRIMARY KEY,
            url VARCHAR(2048) NOT NULL,
            simhash_value NUMERIC(20) NOT NULL,
            clean_text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(url)
        );

        CREATE INDEX IF NOT EXISTS idx_simhash_value ON content_fingerprints(simhash_value);
        CREATE INDEX IF NOT EXISTS idx_url ON content_fingerprints(url);
        """

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(create_table_sql)
            logger.info("Tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create tables: {e}")
            raise

    def _calculate_hamming_distance(self, hash1, hash2) -> int:
        """计算两个SimHash值的汉明距离 - 纯Python实现避免PostgreSQL BIT_COUNT问题"""
        try:
            # 转换为整数（处理decimal.Decimal类型）
            hash1_int = int(hash1)
            hash2_int = int(hash2)
            
            # 计算异或并统计1的个数
            xor_result = hash1_int ^ hash2_int
            distance = bin(xor_result).count('1')
            
            # 验证距离在合理范围内（0-64位）
            if distance < 0 or distance > 64:
                logger.warning(f"Unusual hamming distance {distance} for hashes {hash1_int} and {hash2_int}")
            
            return distance
        except Exception as e:
            logger.error(f"Error calculating hamming distance: {e}")
            raise

    def insert_content(self, url: str, simhash_value: int, clean_text: str) -> int:
        """插入新内容记录"""
        insert_sql = """
        INSERT INTO content_fingerprints (url, simhash_value, clean_text)
        VALUES (%s, %s, %s)
        ON CONFLICT (url) DO UPDATE SET
            simhash_value = EXCLUDED.simhash_value,
            clean_text = EXCLUDED.clean_text,
            created_at = CURRENT_TIMESTAMP
        RETURNING id;
        """
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(insert_sql, (url, simhash_value, clean_text))
                result = cursor.fetchone()
                return result['id']
        except Exception as e:
            logger.error(f"Failed to insert content: {e}")
            raise
    
    def find_similar_content(self, simhash_value: int, threshold: int = 3, exclude_url: str = None) -> Optional[Dict[Any, Any]]:
        """查找相似内容 - 使用Python计算汉明距离避免PostgreSQL的BIT_COUNT问题"""
        # 优化查询：先获取所有simhash值，然后在Python中计算汉明距离
        if exclude_url:
            query = "SELECT id, url, simhash_value, clean_text, created_at FROM content_fingerprints WHERE url != %s ORDER BY id;"
            params = (exclude_url,)
        else:
            query = "SELECT id, url, simhash_value, clean_text, created_at FROM content_fingerprints ORDER BY id;"
            params = ()
            
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall() or []
                logger.info(f"Found {len(rows)} existing content records for similarity check (excluding {exclude_url if exclude_url else 'none'})")
        except Exception as e:
            logger.error(f"Failed to query similar content: {e}")
            raise

        best_match: Optional[Dict[Any, Any]] = None
        best_distance: Optional[int] = None

        # 在Python中计算汉明距离，避免PostgreSQL的BIT_COUNT函数问题
        for row in rows:
            try:
                distance = self._calculate_hamming_distance(simhash_value, row['simhash_value'])
                logger.debug(f"Hamming distance between {simhash_value} and {row['simhash_value']}: {distance}")
                
                if distance <= threshold:
                    if best_match is None or distance < best_distance:
                        best_match = dict(row)
                        best_distance = distance
                        logger.info(f"Found better match: ID {row['id']}, distance {distance}")
            except Exception as e:
                logger.warning(f"Error calculating distance for record {row['id']}: {e}")
                continue

        if best_match is not None and best_distance is not None:
            best_match['hamming_distance'] = best_distance
            logger.info(f"Best match found: ID {best_match['id']}, distance {best_distance}")
        else:
            logger.info("No similar content found within threshold")
            
        return best_match

    def get_content_by_id(self, content_id: int) -> Optional[Dict[Any, Any]]:
        """根据ID获取内容"""
        select_sql = """
        SELECT id, url, simhash_value, clean_text, created_at
        FROM content_fingerprints
        WHERE id = %s;
        """
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(select_sql, (content_id,))
                result = cursor.fetchone()
                return dict(result) if result else None
        except Exception as e:
            logger.error(f"Failed to get content by id: {e}")
            raise
    
    def close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed")

# 全局数据库实例
db = None

def get_database() -> Database:
    """获取数据库实例"""
    global db
    if db is None:
        db = Database()
    return db

def close_database():
    """关闭数据库连接"""
    global db
    if db:
        db.close()
        db = None