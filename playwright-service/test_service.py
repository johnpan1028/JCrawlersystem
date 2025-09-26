#!/usr/bin/env python3
"""Playwright 微服务测试脚本"""

import asyncio
import sys
import os

# 添加 app 目录到 Python 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from crawler import PlaywrightCrawler
from db import Database

async def test_crawler():
    """测试爬虫功能"""
    print("测试 Playwright 爬虫功能...")
    
    crawler = PlaywrightCrawler()
    
    try:
        await crawler.start_browser()
        print("✓ 浏览器启动成功")
        
        # 测试爬取一个简单的页面
        test_url = "https://httpbin.org/html"
        result = await crawler.crawl_page(test_url)
        
        print(f"✓ 页面爬取成功:")
        print(f"  URL: {result['url']}")
        print(f"  标题: {result['title']}")
        print(f"  内容长度: {len(result['content'])} 字符")
        
    except Exception as e:
        print(f"✗ 爬虫测试失败: {e}")
        return False
    finally:
        await crawler.close_browser()
        print("✓ 浏览器关闭成功")
    
    return True

async def test_database():
    """测试数据库功能"""
    print("\n测试数据库功能...")
    
    # 使用测试数据库 URL
    test_db_url = "postgresql://test:test@localhost:5432/test_db"
    db = Database(test_db_url)
    
    try:
        await db.connect()
        print("✓ 数据库连接成功")
        
        # 测试插入数据
        page_id = await db.insert_page(
            url="https://example.com",
            title="测试页面",
            content="这是测试内容"
        )
        print(f"✓ 数据插入成功，ID: {page_id}")
        
        # 测试查询数据
        page_data = await db.get_page(page_id)
        if page_data:
            print(f"✓ 数据查询成功: {page_data['title']}")
        else:
            print("✗ 数据查询失败")
            return False
            
    except Exception as e:
        print(f"✗ 数据库测试失败: {e}")
        print("  注意: 需要先启动 PostgreSQL 数据库")
        return False
    finally:
        await db.disconnect()
        print("✓ 数据库连接关闭")
    
    return True

async def main():
    """主测试函数"""
    print("Playwright 微服务功能测试")
    print("=" * 40)
    
    # 测试爬虫功能
    crawler_ok = await test_crawler()
    
    # 测试数据库功能（可选，需要数据库运行）
    # database_ok = await test_database()
    
    print("\n测试结果:")
    print(f"爬虫功能: {'✓ 通过' if crawler_ok else '✗ 失败'}")
    # print(f"数据库功能: {'✓ 通过' if database_ok else '✗ 失败'}")
    
    if crawler_ok:
        print("\n✓ 微服务核心功能测试通过！")
        return True
    else:
        print("\n✗ 微服务测试失败")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)