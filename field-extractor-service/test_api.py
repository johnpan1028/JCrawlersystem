#!/usr/bin/env python3
import requests
import json

# 测试数据
test_cases = [
    {
        "name": "中文商品信息测试",
        "data": {
            "url": "https://example.com/product1",
            "clean_text": "作者：张三 发布时间：2025-01-15 价格：￥199.00 评论：25条评论 这是一个很好的商品介绍"
        }
    },
    {
        "name": "英文商品信息测试",
        "data": {
            "url": "https://example.com/product2",
            "clean_text": "by John Doe published on 2025-01-20 price $29.99 50 comments this is a great product"
        }
    },
    {
        "name": "混合格式测试",
        "data": {
            "url": "https://example.com/product3",
            "clean_text": "发布者：李四 2025年1月10日 售价：299元 评价：100 商品质量很好"
        }
    },
    {
        "name": "部分字段测试",
        "data": {
            "url": "https://example.com/product4",
            "clean_text": "作者：王五 价格：$15.50 这个产品不错"
        }
    }
]

def test_extract_api():
    """测试字段提取API"""
    base_url = "http://localhost:8004"
    
    print("=== Field Extractor Service API 测试 ===")
    print()
    
    # 测试健康检查
    try:
        response = requests.get(f"{base_url}/health")
        print(f"健康检查: {response.status_code} - {response.json()}")
        if response.status_code != 200:
            print("健康检查失败，停止测试")
            return
        print()
    except Exception as e:
        print(f"健康检查失败: {e}")
        return
    
    # 测试字段提取
    for i, test_case in enumerate(test_cases, 1):
        print(f"测试 {i}: {test_case['name']}")
        print(f"输入文本: {test_case['data']['clean_text']}")
        
        try:
            response = requests.post(
                f"{base_url}/extract",
                json=test_case['data'],
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"提取结果:")
                for field, value in result['fields'].items():
                    print(f"  {field}: {value}")
            else:
                print(f"请求失败: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"请求异常: {e}")
        
        print("-" * 50)
        print()

def test_error_cases():
    """测试错误情况"""
    base_url = "http://localhost:8004"
    
    print("=== 错误情况测试 ===")
    print()
    
    # 测试空文本
    print("测试 1: 空文本")
    try:
        response = requests.post(
            f"{base_url}/extract",
            json={"url": "https://example.com", "clean_text": ""},
            headers={"Content-Type": "application/json"}
        )
        print(f"状态码: {response.status_code}")
        print(f"响应: {response.json()}")
    except Exception as e:
        print(f"请求异常: {e}")
    
    print("-" * 50)
    print()
    
    # 测试缺少字段
    print("测试 2: 缺少必需字段")
    try:
        response = requests.post(
            f"{base_url}/extract",
            json={"url": "https://example.com"},
            headers={"Content-Type": "application/json"}
        )
        print(f"状态码: {response.status_code}")
        print(f"响应: {response.json()}")
    except Exception as e:
        print(f"请求异常: {e}")
    
    print("-" * 50)
    print()

if __name__ == "__main__":
    test_extract_api()
    test_error_cases()
    print("测试完成！")