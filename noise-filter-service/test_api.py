#!/usr/bin/env python3
import requests
import json

# 测试根路径
print("Testing root endpoint...")
try:
    response = requests.get("http://localhost:8080/")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*50 + "\n")

# 测试过滤接口
print("Testing filter endpoint...")
test_data = {
    "url": "https://example.com",
    "clean_text": "<html><body><p>This is test content that should be filtered.</p></body></html>"
}

try:
    response = requests.post(
        "http://localhost:8080/filter",
        json=test_data,
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"URL: {result['url']}")
        print(f"Tool: {result['tool']}")
        print(f"Filtered text: {result['filtered_text']}")
    else:
        print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*50 + "\n")

# 测试健康检查
print("Testing health endpoint...")
try:
    response = requests.get("http://localhost:8080/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*50 + "\n")

# 测试API文档
print("Testing docs endpoint...")
try:
    response = requests.get("http://localhost:8080/docs")
    print(f"Status: {response.status_code}")
    print(f"Content-Type: {response.headers.get('content-type', 'N/A')}")
except Exception as e:
    print(f"Error: {e}")