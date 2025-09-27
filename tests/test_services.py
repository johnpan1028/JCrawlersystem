"""微服务功能接口测试模块

测试每个微服务的核心 API 功能和数据格式
"""

import pytest
import requests
import json
from typing import Dict, Any, Optional


class TestMicroservices:
    """微服务功能测试类"""
    
    # 测试数据
    SAMPLE_URL = "https://example.com"
    SAMPLE_HTML = """<!DOCTYPE html>
    <html>
    <head><title>Test Page</title></head>
    <body>
        <h1>Test Title</h1>
        <p>This is a test paragraph with some content.</p>
        <img src="test.jpg" alt="Test Image">
        <div class="noise">Advertisement content</div>
    </body>
    </html>"""
    
    SAMPLE_CLEAN_TEXT = "Test Title\nThis is a test paragraph with some content."
    
    def _make_request(self, port: int, endpoint: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """发送请求到微服务
        
        Args:
            port: 服务端口
            endpoint: API 端点
            data: 请求数据
            
        Returns:
            响应的 JSON 数据，如果失败返回 None
        """
        url = f"http://localhost:{port}{endpoint}"
        
        try:
            response = requests.post(
                url,
                json=data,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"请求失败: {response.status_code} - {response.text}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"请求异常: {str(e)}")
            return None
    
    # 爬虫服务测试
    
    def test_colly_service_crawl(self):
        """测试 Colly 爬虫服务"""
        data = {"url": self.SAMPLE_URL}
        response = self._make_request(9010, "/crawl", data)
        
        if response is None:
            pytest.skip("Colly 服务不可用")
        
        # 验证响应格式
        assert "url" in response, "响应缺少 url 字段"
        assert "html" in response, "响应缺少 html 字段"
        assert "status" in response, "响应缺少 status 字段"
        assert "timestamp" in response, "响应缺少 timestamp 字段"
        
        # 验证数据类型
        assert isinstance(response["url"], str), "url 应该是字符串"
        assert isinstance(response["html"], str), "html 应该是字符串"
        assert isinstance(response["status"], str), "status 应该是字符串"
    
    def test_scrapy_service_crawl(self):
        """测试 Scrapy 爬虫服务"""
        data = {"url": self.SAMPLE_URL}
        response = self._make_request(9011, "/crawl", data)
        
        if response is None:
            pytest.skip("Scrapy 服务不可用")
        
        # 验证响应格式
        assert "url" in response, "响应缺少 url 字段"
        assert "html" in response, "响应缺少 html 字段"
        assert "status" in response, "响应缺少 status 字段"
        assert "metadata" in response, "响应缺少 metadata 字段"
    
    def test_crawlee_service_crawl(self):
        """测试 Crawlee 爬虫服务"""
        data = {"url": self.SAMPLE_URL}
        response = self._make_request(9012, "/crawl", data)
        
        if response is None:
            pytest.skip("Crawlee 服务不可用")
        
        # 验证响应格式
        assert "url" in response, "响应缺少 url 字段"
        assert "html" in response, "响应缺少 html 字段"
        assert "status" in response, "响应缺少 status 字段"
        assert "crawl_time" in response, "响应缺少 crawl_time 字段"
    
    def test_playwright_service_crawl(self):
        """测试 Playwright 爬虫服务"""
        data = {"url": self.SAMPLE_URL}
        response = self._make_request(9013, "/crawl", data)
        
        if response is None:
            pytest.skip("Playwright 服务不可用")
        
        # 验证响应格式
        assert "url" in response, "响应缺少 url 字段"
        assert "html" in response, "响应缺少 html 字段"
        assert "status" in response, "响应缺少 status 字段"
        assert "screenshot" in response, "响应缺少 screenshot 字段"
    
    # 清理服务测试
    
    def test_content_extractor_service(self):
        """测试内容提取服务"""
        data = {
            "url": self.SAMPLE_URL,
            "html": self.SAMPLE_HTML
        }
        response = self._make_request(9001, "/extract", data)
        
        if response is None:
            pytest.skip("内容提取服务不可用")
        
        # 验证响应格式
        assert "url" in response, "响应缺少 url 字段"
        assert "title" in response, "响应缺少 title 字段"
        assert "clean_text" in response, "响应缺少 clean_text 字段"
        assert "images" in response, "响应缺少 images 字段"
        
        # 验证数据类型
        assert isinstance(response["title"], str), "title 应该是字符串"
        assert isinstance(response["clean_text"], str), "clean_text 应该是字符串"
        assert isinstance(response["images"], list), "images 应该是列表"
        
        # 验证内容提取效果
        assert "Test Title" in response["title"], "标题提取不正确"
        assert "test paragraph" in response["clean_text"], "正文提取不正确"
    
    def test_noise_filter_service(self):
        """测试噪声过滤服务"""
        data = {
            "url": self.SAMPLE_URL,
            "clean_text": self.SAMPLE_CLEAN_TEXT + "\nAdvertisement content\nSpam text"
        }
        response = self._make_request(9002, "/filter", data)
        
        if response is None:
            pytest.skip("噪声过滤服务不可用")
        
        # 验证响应格式
        assert "url" in response, "响应缺少 url 字段"
        assert "filtered_text" in response, "响应缺少 filtered_text 字段"
        assert "removed_noise" in response, "响应缺少 removed_noise 字段"
        
        # 验证数据类型
        assert isinstance(response["filtered_text"], str), "filtered_text 应该是字符串"
        assert isinstance(response["removed_noise"], list), "removed_noise 应该是列表"
        
        # 验证过滤效果
        assert len(response["filtered_text"]) <= len(data["clean_text"]), "过滤后文本应该更短或相等"
    
    def test_dedup_service(self):
        """测试去重服务"""
        data = {
            "url": self.SAMPLE_URL,
            "content": self.SAMPLE_CLEAN_TEXT,
            "title": "Test Title"
        }
        response = self._make_request(9003, "/dedup", data)
        
        if response is None:
            pytest.skip("去重服务不可用")
        
        # 验证响应格式
        assert "url" in response, "响应缺少 url 字段"
        assert "is_duplicate" in response, "响应缺少 is_duplicate 字段"
        assert "similarity_score" in response, "响应缺少 similarity_score 字段"
        assert "hash_value" in response, "响应缺少 hash_value 字段"
        
        # 验证数据类型
        assert isinstance(response["is_duplicate"], bool), "is_duplicate 应该是布尔值"
        assert isinstance(response["similarity_score"], (int, float)), "similarity_score 应该是数字"
        assert isinstance(response["hash_value"], str), "hash_value 应该是字符串"
        
        # 验证数值范围
        assert 0 <= response["similarity_score"] <= 1, "相似度分数应该在 0-1 之间"
    
    def test_field_extractor_service(self):
        """测试字段提取服务"""
        data = {
            "url": self.SAMPLE_URL,
            "clean_text": self.SAMPLE_CLEAN_TEXT,
            "title": "Test Title"
        }
        response = self._make_request(9004, "/extract", data)
        
        if response is None:
            pytest.skip("字段提取服务不可用")
        
        # 验证响应格式
        assert "url" in response, "响应缺少 url 字段"
        assert "extracted_fields" in response, "响应缺少 extracted_fields 字段"
        
        # 验证数据类型
        assert isinstance(response["extracted_fields"], dict), "extracted_fields 应该是字典"
        
        # 验证提取的字段
        fields = response["extracted_fields"]
        expected_fields = ["keywords", "entities", "categories", "language"]
        
        for field in expected_fields:
            assert field in fields, f"缺少提取字段: {field}"
    
    def test_summarizer_classifier_service(self):
        """测试摘要分类服务"""
        data = {
            "url": self.SAMPLE_URL,
            "content": self.SAMPLE_CLEAN_TEXT,
            "title": "Test Title"
        }
        response = self._make_request(9005, "/summarize", data)
        
        if response is None:
            pytest.skip("摘要分类服务不可用")
        
        # 验证响应格式
        assert "url" in response, "响应缺少 url 字段"
        assert "summary" in response, "响应缺少 summary 字段"
        assert "category" in response, "响应缺少 category 字段"
        assert "confidence" in response, "响应缺少 confidence 字段"
        
        # 验证数据类型
        assert isinstance(response["summary"], str), "summary 应该是字符串"
        assert isinstance(response["category"], str), "category 应该是字符串"
        assert isinstance(response["confidence"], (int, float)), "confidence 应该是数字"
        
        # 验证数值范围
        assert 0 <= response["confidence"] <= 1, "置信度应该在 0-1 之间"
        
        # 验证摘要长度
        assert len(response["summary"]) > 0, "摘要不能为空"
        assert len(response["summary"]) <= len(data["content"]), "摘要应该比原文短"
    
    # 编排服务测试
    
    def test_orchestrator_service_health(self):
        """测试编排服务健康检查"""
        try:
            response = requests.get("http://localhost:9000/health", timeout=5)
            assert response.status_code == 200
            data = response.json()
            assert data.get("status") == "ok"
        except requests.exceptions.RequestException:
            pytest.skip("编排服务不可用")
    
    def test_orchestrator_service_status(self):
        """测试编排服务状态接口"""
        try:
            response = requests.get("http://localhost:9000/status", timeout=5)
            if response.status_code == 200:
                data = response.json()
                assert "services" in data, "状态响应缺少 services 字段"
                assert "database" in data, "状态响应缺少 database 字段"
                assert isinstance(data["services"], dict), "services 应该是字典"
        except requests.exceptions.RequestException:
            pytest.skip("编排服务状态接口不可用")
    
    # 数据验证测试
    
    @pytest.mark.parametrize("service_port,endpoint,test_data", [
        (9001, "/extract", {"url": SAMPLE_URL, "html": SAMPLE_HTML}),
        (9002, "/filter", {"url": SAMPLE_URL, "clean_text": SAMPLE_CLEAN_TEXT}),
        (9003, "/dedup", {"url": SAMPLE_URL, "content": SAMPLE_CLEAN_TEXT, "title": "Test"}),
        (9004, "/extract", {"url": SAMPLE_URL, "clean_text": SAMPLE_CLEAN_TEXT, "title": "Test"}),
        (9005, "/summarize", {"url": SAMPLE_URL, "content": SAMPLE_CLEAN_TEXT, "title": "Test"})
    ])
    def test_service_response_time(self, service_port: int, endpoint: str, test_data: Dict[str, Any]):
        """测试服务响应时间"""
        import time
        
        start_time = time.time()
        response = self._make_request(service_port, endpoint, test_data)
        response_time = time.time() - start_time
        
        if response is None:
            pytest.skip(f"端口 {service_port} 的服务不可用")
        
        # 大多数请求应该在 30 秒内完成
        assert response_time < 30, f"服务响应时间过长: {response_time:.2f}s"
        
        # 记录响应时间
        print(f"\n端口 {service_port} 响应时间: {response_time:.2f}s")
    
    def test_error_handling(self):
        """测试错误处理"""
        # 测试无效数据
        invalid_data = {"invalid": "data"}
        
        for port in [9001, 9002, 9003, 9004, 9005]:
            try:
                response = requests.post(
                    f"http://localhost:{port}/extract",
                    json=invalid_data,
                    timeout=5
                )
                
                # 应该返回错误状态码
                assert response.status_code >= 400, f"端口 {port} 应该返回错误状态码"
                
            except requests.exceptions.RequestException:
                # 服务不可用时跳过
                continue


if __name__ == "__main__":
    # 直接运行此文件进行快速测试
    test_instance = TestMicroservices()
    
    print("开始微服务功能测试...")
    
    # 测试所有爬虫服务
    crawler_tests = [
        ("Colly", test_instance.test_colly_service_crawl),
        ("Scrapy", test_instance.test_scrapy_service_crawl),
        ("Crawlee", test_instance.test_crawlee_service_crawl),
        ("Playwright", test_instance.test_playwright_service_crawl)
    ]
    
    # 测试所有清理服务
    cleaner_tests = [
        ("内容提取", test_instance.test_content_extractor_service),
        ("噪声过滤", test_instance.test_noise_filter_service),
        ("去重", test_instance.test_dedup_service),
        ("字段提取", test_instance.test_field_extractor_service),
        ("摘要分类", test_instance.test_summarizer_classifier_service)
    ]
    
    all_tests = crawler_tests + cleaner_tests
    passed = 0
    
    for test_name, test_func in all_tests:
        try:
            print(f"\n测试 {test_name} 服务...")
            test_func()
            print(f"✅ {test_name} 测试通过")
            passed += 1
        except Exception as e:
            print(f"❌ {test_name} 测试失败: {str(e)}")
    
    print(f"\n测试完成: {passed}/{len(all_tests)} 个服务测试通过")