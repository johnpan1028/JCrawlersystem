#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 FastAPI 接口功能（不连接真实数据库）
"""

import json
import requests
import time
from threading import Thread
import subprocess
import sys
import os

def start_test_server():
    """启动测试服务器"""
    # 设置模拟的数据库URL
    os.environ['DATABASE_URL'] = 'postgresql://test:test@localhost:5432/test_db'
    
    # 启动服务器
    cmd = [sys.executable, '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8001']
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

def test_health_endpoint():
    """测试健康检查接口"""
    try:
        response = requests.get('http://127.0.0.1:8001/health', timeout=5)
        print(f"健康检查状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"健康检查响应: {json.dumps(data, indent=2, ensure_ascii=False)}")
            return True
    except Exception as e:
        print(f"健康检查失败: {e}")
    return False

def test_root_endpoint():
    """测试根接口"""
    try:
        response = requests.get('http://127.0.0.1:8001/', timeout=5)
        print(f"根接口状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"根接口响应: {json.dumps(data, indent=2, ensure_ascii=False)}")
            return True
    except Exception as e:
        print(f"根接口测试失败: {e}")
    return False

def test_dedup_endpoint():
    """测试去重接口（会因为数据库连接失败而返回错误，但可以验证接口存在）"""
    try:
        test_data = {
            "url": "https://example.com/test",
            "clean_text": "这是一段用于测试去重功能的文本内容"
        }
        
        response = requests.post(
            'http://127.0.0.1:8001/dedup',
            json=test_data,
            timeout=5
        )
        
        print(f"去重接口状态码: {response.status_code}")
        print(f"去重接口响应: {response.text}")
        
        # 即使数据库连接失败，接口应该存在并返回500错误
        return response.status_code in [200, 500]
        
    except Exception as e:
        print(f"去重接口测试失败: {e}")
    return False

def test_docs_endpoint():
    """测试API文档接口"""
    try:
        response = requests.get('http://127.0.0.1:8001/docs', timeout=5)
        print(f"API文档状态码: {response.status_code}")
        return response.status_code == 200
    except Exception as e:
        print(f"API文档测试失败: {e}")
    return False

def main():
    """主测试函数"""
    print("=== FastAPI 接口测试 ===")
    print("注意: 由于没有真实数据库连接，部分接口可能返回错误，但这是预期的")
    print()
    
    # 启动测试服务器
    print("启动测试服务器...")
    server_process = start_test_server()
    
    # 等待服务器启动
    time.sleep(3)
    
    try:
        # 测试各个接口
        tests = [
            ("健康检查接口", test_health_endpoint),
            ("根接口", test_root_endpoint),
            ("API文档接口", test_docs_endpoint),
            ("去重接口", test_dedup_endpoint),
        ]
        
        results = []
        for test_name, test_func in tests:
            print(f"\n--- 测试 {test_name} ---")
            result = test_func()
            results.append((test_name, result))
            print(f"{test_name}: {'✅ 通过' if result else '❌ 失败'}")
        
        # 总结
        print("\n=== 测试总结 ===")
        passed = sum(1 for _, result in results if result)
        total = len(results)
        print(f"通过: {passed}/{total}")
        
        for test_name, result in results:
            status = "✅" if result else "❌"
            print(f"{status} {test_name}")
        
        if passed == total:
            print("\n🎉 所有测试通过！")
        else:
            print(f"\n⚠️  {total - passed} 个测试失败")
            
    finally:
        # 停止服务器
        print("\n停止测试服务器...")
        server_process.terminate()
        server_process.wait()
        print("测试完成")

if __name__ == "__main__":
    main()