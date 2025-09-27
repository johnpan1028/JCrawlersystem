#!/usr/bin/env python3
"""
测试数据库初始化脚本
这个脚本测试 init_db.py 的基本功能，不需要实际的数据库连接
"""

import os
import sys
from unittest.mock import patch, MagicMock

# 添加当前目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """测试所有模块是否能正确导入"""
    try:
        import models
        import init_db
        print("✅ 所有模块导入成功")
        return True
    except ImportError as e:
        print(f"❌ 模块导入失败: {e}")
        return False

def test_models():
    """测试 ORM 模型定义"""
    try:
        from models import RawPage, CleanPage, DedupRecord, Base
        
        # 检查模型是否正确定义
        assert hasattr(RawPage, '__tablename__')
        assert hasattr(CleanPage, '__tablename__')
        assert hasattr(DedupRecord, '__tablename__')
        
        # 检查表名
        assert RawPage.__tablename__ == 'raw_pages'
        assert CleanPage.__tablename__ == 'clean_pages'
        assert DedupRecord.__tablename__ == 'dedup_records'
        
        print("✅ ORM 模型定义正确")
        return True
    except Exception as e:
        print(f"❌ ORM 模型测试失败: {e}")
        return False

def test_database_config():
    """测试数据库配置类"""
    try:
        from init_db import DatabaseConfig
        
        # 测试默认配置
        config = DatabaseConfig()
        print(f"配置对象创建成功: {config}")
        print(f"pool_size: {config.pool_size}")
        print(f"max_overflow: {config.max_overflow}")
        
        assert config.pool_size == 10
        assert config.max_overflow == 20
        
        print("✅ 数据库配置类测试通过")
        return True
    except Exception as e:
        import traceback
        print(f"❌ 数据库配置测试失败: {e}")
        print(f"详细错误: {traceback.format_exc()}")
        return False

def test_database_manager():
    """测试数据库管理器类"""
    try:
        from init_db import DatabaseManager, DatabaseConfig
        
        # 测试基本实例化
        config = DatabaseConfig()
        manager = DatabaseManager(config)
        
        # 测试属性存在
        assert hasattr(manager, 'config')
        assert hasattr(manager, 'engine')
        assert hasattr(manager, 'session_factory')
        assert hasattr(manager, 'test_connection')
        assert hasattr(manager, 'create_tables')
        
        print("✅ 数据库管理器测试通过")
        return True
    except Exception as e:
        print(f"❌ 数据库管理器测试失败: {e}")
        return False

def test_init_functions():
    """测试初始化函数"""
    try:
        from init_db import initialize_database, get_database_info
        
        # 这些函数存在且可调用
        assert callable(initialize_database)
        assert callable(get_database_info)
        
        print("✅ 初始化函数定义正确")
        return True
    except Exception as e:
        print(f"❌ 初始化函数测试失败: {e}")
        return False

def main():
    """运行所有测试"""
    print("🚀 开始测试数据库初始化脚本...\n")
    
    tests = [
        ("模块导入", test_imports),
        ("ORM 模型", test_models),
        ("数据库配置", test_database_config),
        ("数据库管理器", test_database_manager),
        ("初始化函数", test_init_functions),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 测试: {test_name}")
        if test_func():
            passed += 1
        else:
            print(f"   测试 '{test_name}' 失败")
    
    print(f"\n📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！数据库初始化脚本准备就绪。")
        return True
    else:
        print("❌ 部分测试失败，请检查代码。")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)