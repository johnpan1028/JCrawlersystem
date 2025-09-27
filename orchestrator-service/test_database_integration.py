#!/usr/bin/env python3
"""
测试orchestrator-service的数据库集成功能

这个脚本测试:
1. 数据库连接
2. 数据库操作功能
3. API路由的数据库集成
"""

import os
import sys
import requests
import json
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_database_connection():
    """
    测试数据库连接功能
    """
    print("\n=== 测试数据库连接 ===")
    
    try:
        from app.database import test_db_connection, db_ops
        
        # 测试连接
        print("测试数据库连接...")
        is_connected = test_db_connection()
        print(f"数据库连接状态: {'✅ 成功' if is_connected else '❌ 失败'}")
        
        if not is_connected:
            print("⚠️ 数据库连接失败，请检查DATABASE_URL环境变量")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ 数据库连接测试失败: {e}")
        return False

def test_database_operations():
    """
    测试数据库操作功能
    """
    print("\n=== 测试数据库操作 ===")
    
    try:
        from app.database import db_ops
        
        # 测试保存页面
        print("测试保存原始页面...")
        test_url = f"https://example.com/test-{datetime.now().timestamp()}"
        saved_page = db_ops.save_raw_page(
            url=test_url,
            title="测试页面",
            content_raw="<html><body>测试内容</body></html>",
            source="test",
            simhash=12345678901234567890
        )
        
        if saved_page:
            print(f"✅ 成功保存页面，ID: {saved_page.id}")
            
            # 测试获取页面
            print("测试获取页面...")
            retrieved_page = db_ops.get_raw_page_by_url(test_url)
            if retrieved_page:
                print(f"✅ 成功获取页面: {retrieved_page.title}")
            else:
                print("❌ 获取页面失败")
                return False
                
            # 测试统计功能
            print("测试统计功能...")
            source_counts = db_ops.get_page_count_by_source()
            print(f"✅ 各来源页面数量: {source_counts}")
            
            recent_pages = db_ops.get_recent_pages(limit=3)
            print(f"✅ 最近页面数量: {len(recent_pages)}")
            
            return True
        else:
            print("❌ 保存页面失败")
            return False
            
    except Exception as e:
        print(f"❌ 数据库操作测试失败: {e}")
        return False

def test_api_endpoints():
    """
    测试API端点的数据库集成
    注意: 需要先启动orchestrator-service
    """
    print("\n=== 测试API端点 ===")
    
    base_url = "http://localhost:9000"
    
    try:
        # 测试数据库健康检查
        print("测试数据库健康检查API...")
        response = requests.get(f"{base_url}/database/health", timeout=5)
        if response.status_code == 200:
            health_data = response.json()
            print(f"✅ 数据库健康状态: {health_data}")
        else:
            print(f"❌ 健康检查失败: {response.status_code}")
            return False
            
        # 测试数据库统计
        print("测试数据库统计API...")
        response = requests.get(f"{base_url}/database/stats", timeout=5)
        if response.status_code == 200:
            stats_data = response.json()
            print(f"✅ 数据库统计: 总页面数 {stats_data.get('total_pages', 0)}")
            print(f"   各来源统计: {stats_data.get('pages_by_source', {})}")
        else:
            print(f"❌ 统计API失败: {response.status_code}")
            return False
            
        return True
        
    except requests.exceptions.ConnectionError:
        print("⚠️ 无法连接到orchestrator-service，请确保服务已启动")
        print("   可以运行: cd orchestrator-service && python -m uvicorn app.main:app --reload")
        return False
    except Exception as e:
        print(f"❌ API测试失败: {e}")
        return False

def main():
    """
    主测试函数
    """
    print("🚀 开始测试orchestrator-service数据库集成")
    
    # 检查环境变量
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("❌ 未设置DATABASE_URL环境变量")
        print("   请设置: export DATABASE_URL='postgresql://user:password@localhost:5432/jcrawler'")
        return False
    
    print(f"📊 使用数据库: {database_url.split('@')[-1] if '@' in database_url else database_url}")
    
    # 运行测试
    tests = [
        ("数据库连接", test_database_connection),
        ("数据库操作", test_database_operations),
        ("API端点", test_api_endpoints)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name}测试异常: {e}")
            results.append((test_name, False))
    
    # 输出结果
    print("\n" + "="*50)
    print("📋 测试结果汇总:")
    all_passed = True
    for test_name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"   {test_name}: {status}")
        if not passed:
            all_passed = False
    
    if all_passed:
        print("\n🎉 所有测试通过！orchestrator-service数据库集成正常")
    else:
        print("\n⚠️ 部分测试失败，请检查配置和数据库连接")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
