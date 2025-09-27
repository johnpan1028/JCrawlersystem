#!/usr/bin/env python3
"""测试 Noise Filter Service 的功能"""

import requests
import json
import time

def test_health_endpoint():
    """测试健康检查接口"""
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("✅ 健康检查接口正常")
            print(f"   响应: {response.json()}")
            return True
        else:
            print(f"❌ 健康检查失败，状态码: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ 健康检查请求失败: {e}")
        return False

def test_filter_endpoint():
    """测试文本过滤接口"""
    test_data = {
        "url": "https://example.com/test-article",
        "clean_text": """
        <html>
        <head><title>测试文章</title></head>
        <body>
            <div class="header">网站头部</div>
            <nav>导航菜单</nav>
            <main>
                <h1>这是文章标题</h1>
                <p>这是第一段正文内容，包含了重要的信息。这段文字应该被保留下来，因为它是文章的主要内容。</p>
                <p>这是第二段正文内容，继续描述文章的主要观点。这些内容对读者来说是有价值的信息。</p>
                <div class="ads">这是广告内容，应该被过滤掉</div>
                <p>这是第三段正文，总结了文章的要点。</p>
            </main>
            <aside>侧边栏内容</aside>
            <footer>页面底部信息</footer>
        </body>
        </html>
        """
    }
    
    try:
        response = requests.post(
            "http://localhost:8000/filter",
            json=test_data,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ 文本过滤接口正常")
            print(f"   URL: {result['url']}")
            print(f"   工具: {result['tool']}")
            print(f"   过滤后文本长度: {len(result['filtered_text'])} 字符")
            print(f"   过滤后文本预览: {result['filtered_text'][:200]}...")
            return True
        else:
            print(f"❌ 文本过滤失败，状态码: {response.status_code}")
            print(f"   错误信息: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 文本过滤请求失败: {e}")
        return False

def test_root_endpoint():
    """测试根路径接口"""
    try:
        response = requests.get("http://localhost:8000/", timeout=5)
        if response.status_code == 200:
            print("✅ 根路径接口正常")
            print(f"   响应: {response.json()}")
            return True
        else:
            print(f"❌ 根路径接口失败，状态码: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ 根路径请求失败: {e}")
        return False

def main():
    """主测试函数"""
    print("🚀 开始测试 Noise Filter Service...")
    print("="*50)
    
    # 等待服务启动
    print("⏳ 等待服务启动...")
    time.sleep(2)
    
    # 运行测试
    tests = [
        ("根路径接口", test_root_endpoint),
        ("健康检查接口", test_health_endpoint),
        ("文本过滤接口", test_filter_endpoint)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🧪 测试 {test_name}...")
        if test_func():
            passed += 1
        print("-" * 30)
    
    print(f"\n📊 测试结果: {passed}/{total} 通过")
    
    if passed == total:
        print("🎉 所有测试通过！服务运行正常。")
        return True
    else:
        print("⚠️  部分测试失败，请检查服务状态。")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)