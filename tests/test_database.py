#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JCrawlersystem 数据库一致性测试

测试内容:
1. 数据库连接测试
2. 表结构完整性验证
3. 数据约束检查
4. 关联关系验证
5. 数据一致性检查
6. 索引和性能测试
"""

import pytest
import os
import sys
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Dict, Any

# 添加项目路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'database'))

from sqlalchemy import (
    create_engine, text, inspect, MetaData,
    Integer, String, Text, DateTime, BigInteger, 
    Numeric, ForeignKey, ARRAY, JSON
)
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError, DataError
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP

try:
    from database.models import Base, RawPage, CleanPage, DedupRecord, DatabaseQueries
    from database.init_db import DatabaseManager, DatabaseConfig
except ImportError:
    from models import Base, RawPage, CleanPage, DedupRecord, DatabaseQueries
    from init_db import DatabaseManager, DatabaseConfig


class TestDatabaseConnection:
    """
    数据库连接测试类
    """
    
    @pytest.fixture(scope="class")
    def db_manager(self):
        """数据库管理器fixture"""
        config = DatabaseConfig()
        manager = DatabaseManager(config)
        yield manager
        # 清理
        if manager._engine:
            manager._engine.dispose()
    
    @pytest.fixture(scope="class")
    def db_session(self, db_manager):
        """数据库会话fixture"""
        session = db_manager.session_factory()
        yield session
        session.close()
    
    def test_database_connection(self, db_manager):
        """测试数据库连接"""
        engine = db_manager.engine
        assert engine is not None
        
        # 测试连接
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 as test_value"))
            assert result.fetchone()[0] == 1
    
    def test_database_version(self, db_session):
        """测试数据库版本"""
        result = db_session.execute(text("SELECT version()"))
        version = result.fetchone()[0]
        assert "PostgreSQL" in version
        print(f"Database version: {version}")
    
    def test_connection_pool(self, db_manager):
        """测试连接池"""
        engine = db_manager.engine
        
        # 测试多个连接
        connections = []
        try:
            for i in range(5):
                conn = engine.connect()
                connections.append(conn)
                result = conn.execute(text(f"SELECT {i+1} as conn_test"))
                assert result.fetchone()[0] == i+1
        finally:
            for conn in connections:
                conn.close()


class TestTableStructure:
    """
    表结构完整性测试类
    """
    
    @pytest.fixture(scope="class")
    def db_session(self):
        """数据库会话fixture"""
        manager = DatabaseManager()
        session = manager.session_factory()
        yield session
        session.close()
    
    @pytest.fixture(scope="class")
    def inspector(self, db_session):
        """数据库检查器fixture"""
        return inspect(db_session.bind)
    
    def test_tables_exist(self, inspector):
        """测试所有必需的表是否存在"""
        expected_tables = ['raw_pages', 'clean_pages', 'dedup_records']
        actual_tables = inspector.get_table_names()
        
        for table in expected_tables:
            assert table in actual_tables, f"Table {table} does not exist"
        
        print(f"Found tables: {actual_tables}")
    
    def test_raw_pages_structure(self, inspector):
        """测试raw_pages表结构"""
        columns = inspector.get_columns('raw_pages')
        column_names = [col['name'] for col in columns]
        
        expected_columns = [
            'id', 'url', 'title', 'content_raw', 'source', 
            'fetched_at', 'simhash', 'page_metadata', 'status'
        ]
        
        for col in expected_columns:
            assert col in column_names, f"Column {col} missing in raw_pages"
        
        # 检查主键
        pk_constraint = inspector.get_pk_constraint('raw_pages')
        assert pk_constraint['constrained_columns'] == ['id']
        
        # 检查约束
        constraints = inspector.get_check_constraints('raw_pages')
        constraint_names = [c['name'] for c in constraints]
        assert 'ck_raw_pages_source' in constraint_names
        assert 'ck_raw_pages_status' in constraint_names
    
    def test_clean_pages_structure(self, inspector):
        """测试clean_pages表结构"""
        columns = inspector.get_columns('clean_pages')
        column_names = [col['name'] for col in columns]
        
        expected_columns = [
            'id', 'raw_page_id', 'content_clean', 'summary', 
            'tags', 'fields', 'cleaned_at', 'quality_score'
        ]
        
        for col in expected_columns:
            assert col in column_names, f"Column {col} missing in clean_pages"
        
        # 检查外键
        fk_constraints = inspector.get_foreign_keys('clean_pages')
        assert len(fk_constraints) > 0
        assert fk_constraints[0]['referred_table'] == 'raw_pages'
    
    def test_dedup_records_structure(self, inspector):
        """测试dedup_records表结构"""
        columns = inspector.get_columns('dedup_records')
        column_names = [col['name'] for col in columns]
        
        expected_columns = [
            'id', 'raw_page_id', 'duplicate_of', 'similarity_score', 
            'detection_method', 'detected_at'
        ]
        
        for col in expected_columns:
            assert col in column_names, f"Column {col} missing in dedup_records"
        
        # 检查外键
        fk_constraints = inspector.get_foreign_keys('dedup_records')
        assert len(fk_constraints) >= 2  # raw_page_id 和 duplicate_of
    
    def test_indexes(self, inspector):
        """测试索引"""
        # 检查raw_pages索引
        indexes = inspector.get_indexes('raw_pages')
        index_names = [idx['name'] for idx in indexes]
        
        # 应该有唯一约束索引
        unique_constraints = inspector.get_unique_constraints('raw_pages')
        assert len(unique_constraints) > 0
        
        print(f"Raw pages indexes: {index_names}")
        print(f"Unique constraints: {[uc['name'] for uc in unique_constraints]}")


class TestDataConstraints:
    """
    数据约束测试类
    """
    
    @pytest.fixture(scope="class")
    def db_session(self):
        """数据库会话fixture"""
        manager = DatabaseManager()
        session = manager.session_factory()
        
        # 清理测试数据
        session.query(DedupRecord).delete()
        session.query(CleanPage).delete()
        session.query(RawPage).delete()
        session.commit()
        
        yield session
        
        # 清理测试数据
        session.query(DedupRecord).delete()
        session.query(CleanPage).delete()
        session.query(RawPage).delete()
        session.commit()
        session.close()
    
    def test_raw_page_constraints(self, db_session):
        """测试RawPage约束"""
        # 测试有效数据
        valid_page = RawPage(
            url="https://example.com/test",
            title="Test Page",
            content_raw="<html>Test content</html>",
            source="colly",
            status="pending"
        )
        db_session.add(valid_page)
        db_session.commit()
        assert valid_page.id is not None
        
        # 测试无效source约束
        with pytest.raises(IntegrityError):
            invalid_page = RawPage(
                url="https://example.com/invalid",
                source="invalid_source",  # 无效的source
                status="pending"
            )
            db_session.add(invalid_page)
            db_session.commit()
        db_session.rollback()
        
        # 测试无效status约束
        with pytest.raises(IntegrityError):
            invalid_page = RawPage(
                url="https://example.com/invalid2",
                source="scrapy",
                status="invalid_status"  # 无效的status
            )
            db_session.add(invalid_page)
            db_session.commit()
        db_session.rollback()
        
        # 测试唯一约束
        with pytest.raises(IntegrityError):
            duplicate_page = RawPage(
                url="https://example.com/test",  # 相同URL
                source="colly",  # 相同source
                status="pending"
            )
            db_session.add(duplicate_page)
            db_session.commit()
        db_session.rollback()
    
    def test_clean_page_constraints(self, db_session):
        """测试CleanPage约束"""
        # 先创建RawPage
        raw_page = RawPage(
            url="https://example.com/clean-test",
            source="scrapy",
            status="completed"
        )
        db_session.add(raw_page)
        db_session.commit()
        
        # 测试有效数据
        valid_clean = CleanPage(
            raw_page_id=raw_page.id,
            content_clean="Clean content",
            summary="Summary",
            tags=["tag1", "tag2"],
            quality_score=Decimal('0.85')
        )
        db_session.add(valid_clean)
        db_session.commit()
        assert valid_clean.id is not None
        
        # 测试质量评分约束
        with pytest.raises((IntegrityError, DataError)):
            invalid_clean = CleanPage(
                raw_page_id=raw_page.id,
                quality_score=Decimal('1.5')  # 超出范围
            )
            db_session.add(invalid_clean)
            db_session.commit()
        db_session.rollback()
    
    def test_dedup_record_constraints(self, db_session):
        """测试DedupRecord约束"""
        # 创建测试页面
        page1 = RawPage(url="https://example.com/page1", source="colly")
        page2 = RawPage(url="https://example.com/page2", source="scrapy")
        db_session.add_all([page1, page2])
        db_session.commit()
        
        # 测试有效数据
        valid_dedup = DedupRecord(
            raw_page_id=page1.id,
            duplicate_of=page2.id,
            similarity_score=Decimal('0.8500'),
            detection_method="simhash"
        )
        db_session.add(valid_dedup)
        db_session.commit()
        assert valid_dedup.id is not None
        
        # 测试相似度评分约束
        with pytest.raises((IntegrityError, DataError)):
            invalid_dedup = DedupRecord(
                raw_page_id=page1.id,
                similarity_score=Decimal('1.5000')  # 超出范围
            )
            db_session.add(invalid_dedup)
            db_session.commit()
        db_session.rollback()


class TestRelationships:
    """
    关联关系测试类
    """
    
    @pytest.fixture(scope="class")
    def db_session(self):
        """数据库会话fixture"""
        manager = DatabaseManager()
        session = manager.session_factory()
        
        # 清理测试数据
        session.query(DedupRecord).delete()
        session.query(CleanPage).delete()
        session.query(RawPage).delete()
        session.commit()
        
        yield session
        
        # 清理测试数据
        session.query(DedupRecord).delete()
        session.query(CleanPage).delete()
        session.query(RawPage).delete()
        session.commit()
        session.close()
    
    def test_raw_page_clean_page_relationship(self, db_session):
        """测试RawPage和CleanPage的一对一关系"""
        # 创建RawPage
        raw_page = RawPage(
            url="https://example.com/relationship-test",
            source="crawlee",
            content_raw="<html>Original content</html>"
        )
        db_session.add(raw_page)
        db_session.commit()
        
        # 创建关联的CleanPage
        clean_page = CleanPage(
            raw_page_id=raw_page.id,
            content_clean="Clean content",
            summary="Test summary",
            tags=["test", "relationship"]
        )
        db_session.add(clean_page)
        db_session.commit()
        
        # 测试正向关系
        db_session.refresh(raw_page)
        assert raw_page.clean_page is not None
        assert raw_page.clean_page.id == clean_page.id
        
        # 测试反向关系
        db_session.refresh(clean_page)
        assert clean_page.raw_page is not None
        assert clean_page.raw_page.id == raw_page.id
    
    def test_dedup_relationships(self, db_session):
        """测试去重记录的关联关系"""
        # 创建两个页面
        page1 = RawPage(url="https://example.com/original", source="colly")
        page2 = RawPage(url="https://example.com/duplicate", source="scrapy")
        db_session.add_all([page1, page2])
        db_session.commit()
        
        # 创建去重记录
        dedup_record = DedupRecord(
            raw_page_id=page1.id,
            duplicate_of=page2.id,
            similarity_score=Decimal('0.9000'),
            detection_method="content_hash"
        )
        db_session.add(dedup_record)
        db_session.commit()
        
        # 测试关系
        db_session.refresh(page1)
        db_session.refresh(page2)
        
        assert len(page1.dedup_records) == 1
        assert page1.dedup_records[0].duplicate_of == page2.id
        
        assert len(page2.duplicate_records) == 1
        assert page2.duplicate_records[0].raw_page_id == page1.id
    
    def test_cascade_delete(self, db_session):
        """测试级联删除"""
        # 创建完整的数据链
        raw_page = RawPage(url="https://example.com/cascade-test", source="playwright")
        db_session.add(raw_page)
        db_session.commit()
        
        clean_page = CleanPage(
            raw_page_id=raw_page.id,
            content_clean="Clean content for cascade test"
        )
        db_session.add(clean_page)
        db_session.commit()
        
        dedup_record = DedupRecord(
            raw_page_id=raw_page.id,
            similarity_score=Decimal('0.7500')
        )
        db_session.add(dedup_record)
        db_session.commit()
        
        # 记录ID
        raw_page_id = raw_page.id
        clean_page_id = clean_page.id
        dedup_record_id = dedup_record.id
        
        # 删除RawPage
        db_session.delete(raw_page)
        db_session.commit()
        
        # 验证级联删除
        assert db_session.query(RawPage).filter_by(id=raw_page_id).first() is None
        assert db_session.query(CleanPage).filter_by(id=clean_page_id).first() is None
        assert db_session.query(DedupRecord).filter_by(id=dedup_record_id).first() is None


class TestDataConsistency:
    """
    数据一致性测试类
    """
    
    @pytest.fixture(scope="class")
    def db_session(self):
        """数据库会话fixture"""
        manager = DatabaseManager()
        session = manager.session_factory()
        yield session
        session.close()
    
    def test_database_queries(self, db_session):
        """测试数据库查询辅助方法"""
        # 创建测试数据
        test_pages = [
            RawPage(url=f"https://example.com/test{i}", source="colly", status="pending")
            for i in range(3)
        ]
        db_session.add_all(test_pages)
        db_session.commit()
        
        # 测试按状态查询
        pending_pages = DatabaseQueries.get_pages_by_status(db_session, "pending")
        assert len(pending_pages) >= 3
        
        # 测试按URL查询
        found_page = DatabaseQueries.get_raw_page_by_url(
            db_session, "https://example.com/test0", "colly"
        )
        assert found_page is not None
        assert found_page.url == "https://example.com/test0"
        
        # 测试统计信息
        stats = DatabaseQueries.get_statistics(db_session)
        assert stats['total_raw_pages'] >= 3
        assert 'colly' in stats['source_distribution']
    
    def test_data_integrity(self, db_session):
        """测试数据完整性"""
        # 检查孤立的CleanPage记录
        orphaned_clean = db_session.query(CleanPage).filter(
            ~CleanPage.raw_page_id.in_(
                db_session.query(RawPage.id)
            )
        ).count()
        assert orphaned_clean == 0, f"Found {orphaned_clean} orphaned CleanPage records"
        
        # 检查孤立的DedupRecord记录
        orphaned_dedup = db_session.query(DedupRecord).filter(
            ~DedupRecord.raw_page_id.in_(
                db_session.query(RawPage.id)
            )
        ).count()
        assert orphaned_dedup == 0, f"Found {orphaned_dedup} orphaned DedupRecord records"
    
    def test_data_types(self, db_session):
        """测试数据类型"""
        # 创建包含各种数据类型的测试记录
        raw_page = RawPage(
            url="https://example.com/datatype-test",
            source="scrapy",
            simhash=12345678901234567890,
            page_metadata={"key": "value", "number": 123},
            fetched_at=datetime.now(timezone.utc)
        )
        db_session.add(raw_page)
        db_session.commit()
        
        clean_page = CleanPage(
            raw_page_id=raw_page.id,
            tags=["tag1", "tag2", "中文标签"],
            fields={"author": "Test Author", "price": 99.99},
            quality_score=Decimal('0.9500')
        )
        db_session.add(clean_page)
        db_session.commit()
        
        # 验证数据类型
        db_session.refresh(raw_page)
        db_session.refresh(clean_page)
        
        assert isinstance(raw_page.simhash, int)
        assert isinstance(raw_page.page_metadata, dict)
        assert isinstance(raw_page.fetched_at, datetime)
        
        assert isinstance(clean_page.tags, list)
        assert isinstance(clean_page.fields, dict)
        assert isinstance(clean_page.quality_score, Decimal)


class TestPerformance:
    """
    性能测试类
    """
    
    @pytest.fixture(scope="class")
    def db_session(self):
        """数据库会话fixture"""
        manager = DatabaseManager()
        session = manager.session_factory()
        yield session
        session.close()
    
    def test_bulk_insert_performance(self, db_session):
        """测试批量插入性能"""
        import time
        
        # 准备测试数据
        test_pages = [
            RawPage(
                url=f"https://example.com/perf-test-{i}",
                source="colly",
                title=f"Performance Test Page {i}",
                content_raw=f"<html>Content {i}</html>"
            )
            for i in range(100)
        ]
        
        # 测试批量插入
        start_time = time.time()
        db_session.add_all(test_pages)
        db_session.commit()
        end_time = time.time()
        
        insert_time = end_time - start_time
        print(f"Bulk insert of 100 records took: {insert_time:.3f} seconds")
        
        # 性能断言（根据实际情况调整）
        assert insert_time < 5.0, f"Bulk insert too slow: {insert_time:.3f}s"
        
        # 清理测试数据
        db_session.query(RawPage).filter(
            RawPage.url.like("https://example.com/perf-test-%")
        ).delete(synchronize_session=False)
        db_session.commit()
    
    def test_query_performance(self, db_session):
        """测试查询性能"""
        import time
        
        # 测试复杂查询性能
        start_time = time.time()
        
        result = db_session.query(RawPage).join(
            CleanPage, RawPage.id == CleanPage.raw_page_id, isouter=True
        ).filter(
            RawPage.status == 'completed'
        ).limit(50).all()
        
        end_time = time.time()
        query_time = end_time - start_time
        
        print(f"Complex query took: {query_time:.3f} seconds")
        print(f"Query returned {len(result)} records")
        
        # 性能断言
        assert query_time < 2.0, f"Query too slow: {query_time:.3f}s"


if __name__ == "__main__":
    # 运行测试
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "--durations=10"
    ])