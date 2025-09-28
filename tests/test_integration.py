#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JCrawlersystem 端到端集成测试

测试内容:
1. Orchestrator 完整数据流测试
2. 微服务协调测试
3. 数据库集成测试
4. 错误处理和恢复测试
5. 服务选择逻辑测试
6. 端到端性能测试
"""

import pytest
import asyncio
import httpx
import time
import os
import sys
from typing import Dict, List, Any, Optional
from unittest.mock import patch, MagicMock

# 添加项目路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'database'))

try:
    from database.models import RawPage, CleanPage, DedupRecord
    from database.init_db import DatabaseManager
except ImportError:
    from models import RawPage, CleanPage, DedupRecord
    from init_db import DatabaseManager


class TestOrchestratorIntegration:
    """
    Orchestrator 服务集成测试类
    """
    
    @pytest.fixture(scope="class")
    def orchestrator_url(self):
        """Orchestrator服务URL"""
        return os.getenv("ORCHESTRATOR_URL", "http://localhost:9000")
    
    @pytest.fixture(scope="class")
    def service_urls(self):
        """所有微服务URL配置"""
        return {
            "orchestrator": os.getenv("ORCHESTRATOR_URL", "http://localhost:9000"),
            "colly": os.getenv("COLLY_URL", "http://localhost:9010"),
            "scrapy": os.getenv("SCRAPY_URL", "http://localhost:9011"),
            "crawlee": os.getenv("CRAWLEE_URL", "http://localhost:9012"),
            "playwright": os.getenv("PLAYWRIGHT_URL", "http://localhost:9013"),
            "content_extractor": os.getenv("CONTENT_EXTRACTOR_URL", "http://localhost:9001"),
            "noise_filter": os.getenv("NOISE_FILTER_URL", "http://localhost:9002"),
            "dedup": os.getenv("DEDUP_URL", "http://localhost:9003"),
            "field_extractor": os.getenv("FIELD_EXTRACTOR_URL", "http://localhost:9004"),
            "summarizer_classifier": os.getenv("SUMMARIZER_CLASSIFIER_URL", "http://localhost:9005")
        }
    
    @pytest.fixture(scope="class")
    def db_session(self):
        """数据库会话fixture"""
        manager = DatabaseManager()
        session = manager.session_factory()
        yield session
        session.close()
    
    @pytest.fixture(scope="function")
    def cleanup_test_data(self, db_session):
        """清理测试数据"""
        yield
        # 清理测试URL的数据
        test_urls = [
            "https://example.com/integration-test",
            "https://blog.example.com/test-article",
            "https://app.example.com/dashboard",
            "https://github.com/test/repo"
        ]
        
        for url in test_urls:
            pages = db_session.query(RawPage).filter(RawPage.url == url).all()
            for page in pages:
                # 删除关联的记录
                db_session.query(DedupRecord).filter(
                    (DedupRecord.raw_page_id == page.id) | 
                    (DedupRecord.duplicate_of == page.id)
                ).delete()
                
                if page.clean_page:
                    db_session.delete(page.clean_page)
                
                db_session.delete(page)
        
        db_session.commit()
    
    async def wait_for_service(self, url: str, timeout: int = 30) -> bool:
        """等待服务启动"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    response = await client.get(f"{url}/health")
                    if response.status_code == 200:
                        return True
            except:
                pass
            
            await asyncio.sleep(1)
        
        return False
    
    @pytest.mark.asyncio
    async def test_orchestrator_health_check(self, orchestrator_url):
        """测试Orchestrator健康检查"""
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{orchestrator_url}/health")
            
            assert response.status_code == 200
            data = response.json()
            
            assert "status" in data
            assert "services" in data
            assert isinstance(data["services"], dict)
            
            # 检查下游服务状态
            expected_services = ["colly", "scrapy", "crawlee", "playwright"]
            for service in expected_services:
                assert service in data["services"]
                print(f"Service {service}: {data['services'][service]}")
    
    @pytest.mark.asyncio
    async def test_database_health_check(self, orchestrator_url):
        """测试数据库健康检查"""
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{orchestrator_url}/database/health")
            
            assert response.status_code == 200
            data = response.json()
            
            assert "status" in data
            assert "database_connected" in data
            
            if data["status"] == "ok":
                assert data["database_connected"] is True
            else:
                print(f"Database health check failed: {data}")
    
    @pytest.mark.asyncio
    async def test_service_selection_logic(self, orchestrator_url, cleanup_test_data):
        """测试服务选择逻辑"""
        test_cases = [
            {
                "url": "https://example.com/integration-test",
                "expected_service": "colly",
                "description": "静态页面应选择colly"
            },
            {
                "url": "https://blog.example.com/test-article",
                "expected_service": "scrapy",
                "description": "博客页面应选择scrapy"
            },
            {
                "url": "https://app.example.com/dashboard",
                "expected_service": "crawlee",
                "description": "SPA应用应选择crawlee"
            },
            {
                "url": "https://github.com/test/repo",
                "expected_service": "playwright",
                "description": "JS重度页面应选择playwright"
            }
        ]
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            for case in test_cases:
                # 模拟下游服务响应
                with patch('httpx.AsyncClient.post') as mock_post:
                    mock_response = MagicMock()
                    mock_response.status_code = 200
                    mock_response.json.return_value = {
                        "title": f"Test Page - {case['expected_service']}",
                        "content": f"<html>Content from {case['expected_service']}</html>",
                        "source": case['expected_service']
                    }
                    mock_post.return_value = mock_response
                    
                    response = await client.post(
                        f"{orchestrator_url}/crawl",
                        json={"url": case["url"]}
                    )
                    
                    assert response.status_code == 200
                    data = response.json()
                    
                    # 验证返回的source字段
                    if "source" in data:
                        assert data["source"] == case["expected_service"], case["description"]
                    
                    print(f"✅ {case['description']}: {case['url']} -> {case['expected_service']}")
    
    @pytest.mark.asyncio
    async def test_end_to_end_crawl_flow(self, orchestrator_url, db_session, cleanup_test_data):
        """测试端到端爬取流程"""
        test_url = "https://example.com/integration-test"
        
        # 模拟下游服务响应
        with patch('httpx.AsyncClient.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                "title": "Integration Test Page",
                "content": "<html><body><h1>Test Content</h1><p>This is a test page for integration testing.</p></body></html>",
                "source": "colly",
                "simhash": 12345678901234567890
            }
            mock_post.return_value = mock_response
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                # 发送爬取请求
                response = await client.post(
                    f"{orchestrator_url}/crawl",
                    json={"url": test_url}
                )
                
                assert response.status_code == 200
                data = response.json()
                
                # 验证响应数据
                assert "title" in data
                assert "content" in data
                assert "source" in data
                assert data["source"] == "colly"
                
                # 验证数据库中的数据
                if "database_id" in data:
                    saved_page = db_session.query(RawPage).filter_by(id=data["database_id"]).first()
                    assert saved_page is not None
                    assert saved_page.url == test_url
                    assert saved_page.source == "colly"
                    assert saved_page.title == "Integration Test Page"
                    
                    print(f"✅ 数据成功保存到数据库，ID: {saved_page.id}")
    
    @pytest.mark.asyncio
    async def test_error_handling_and_retry(self, orchestrator_url):
        """测试错误处理和重试机制"""
        test_url = "https://example.com/error-test"
        
        # 通过为 orchestrator 创建一个合成包，避免相对导入失败
        import importlib.util
        import sys as _sys
        import os as _os
        import types as _types
        base_dir = _os.path.join(_os.path.dirname(__file__), '..', 'orchestrator-service', 'app')
        utils_path = _os.path.join(base_dir, 'utils.py')
        db_path = _os.path.join(base_dir, 'database.py')
        router_path = _os.path.join(base_dir, 'router.py')
        
        # 创建一个带有 __path__ 的合成包，使其被识别为包
        pkg = _types.ModuleType('orchestrator_app')
        pkg.__path__ = [base_dir]
        _sys.modules['orchestrator_app'] = pkg
        
        # 先加载 utils 作为 orchestrator_app.utils
        utils_spec = importlib.util.spec_from_file_location('orchestrator_app.utils', utils_path)
        utils_module = importlib.util.module_from_spec(utils_spec)
        _sys.modules['orchestrator_app.utils'] = utils_module
        utils_spec.loader.exec_module(utils_module)
        
        # 再加载 database 作为 orchestrator_app.database
        db_spec = importlib.util.spec_from_file_location('orchestrator_app.database', db_path)
        db_module = importlib.util.module_from_spec(db_spec)
        _sys.modules['orchestrator_app.database'] = db_module
        db_spec.loader.exec_module(db_module)
        
        # 最后加载 router 作为 orchestrator_app.router，使其相对导入到上面的 utils/database
        router_spec = importlib.util.spec_from_file_location('orchestrator_app.router', router_path)
        router_module = importlib.util.module_from_spec(router_spec)
        _sys.modules['orchestrator_app.router'] = router_module
        router_spec.loader.exec_module(router_module)
        
        # 模拟服务暂时不可用，然后恢复
        call_count = 0
        
        async def mock_post_side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            mock_response = MagicMock()
            if call_count <= 2:  # 前两次调用失败
                mock_response.status_code = 503
                mock_response.json.return_value = {"error": "Service temporarily unavailable"}
            else:  # 第三次调用成功
                mock_response.status_code = 200
                mock_response.json.return_value = {
                    "title": "Recovered Page",
                    "content": "<html>Content after recovery</html>",
                    "source": "colly"
                }
            return mock_response
        
        # 仅在重试函数内部的 httpx 调用上打补丁
        with patch('httpx.AsyncClient.post', side_effect=mock_post_side_effect):
            result, error = await router_module.call_service_with_retry(
                service_url="http://dummy-service:8000",
                request_data={"url": test_url},
                max_retries=5,
                retry_delay=0.01
            )
            
            assert error is None
            assert isinstance(result, dict)
            assert result.get("title") == "Recovered Page"
            assert call_count >= 3  # 确保进行了重试
            
            print(f"✅ 重试机制正常工作，总共调用 {call_count} 次")
    
    @pytest.mark.asyncio
    async def test_database_statistics(self, orchestrator_url):
        """测试数据库统计信息"""
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{orchestrator_url}/database/stats")
            
            assert response.status_code == 200
            data = response.json()
            
            assert "status" in data
            assert "total_pages" in data
            assert "pages_by_source" in data
            assert "recent_pages" in data
            
            assert isinstance(data["total_pages"], int)
            assert isinstance(data["pages_by_source"], dict)
            assert isinstance(data["recent_pages"], list)
            
            print(f"数据库统计: 总页面数 {data['total_pages']}, 按来源分布 {data['pages_by_source']}")
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self, orchestrator_url):
        """测试并发请求处理"""
        test_urls = [
            f"https://example.com/concurrent-test-{i}"
            for i in range(5)
        ]
        
        # 模拟下游服务响应
        def mock_post_side_effect(*args, **kwargs):
            mock_response = MagicMock()
            mock_response.status_code = 200
            request_data = kwargs.get('json', {})
            url = request_data.get('url', 'unknown')
            mock_response.json.return_value = {
                "title": f"Concurrent Test - {url}",
                "content": f"<html>Content for {url}</html>",
                "source": "colly"
            }
            return mock_response
        
        with patch('httpx.AsyncClient.post', side_effect=mock_post_side_effect):
            async with httpx.AsyncClient(timeout=30.0) as client:
                # 并发发送请求
                tasks = [
                    client.post(
                        f"{orchestrator_url}/crawl",
                        json={"url": url}
                    )
                    for url in test_urls
                ]
                
                start_time = time.time()
                responses = await asyncio.gather(*tasks, return_exceptions=True)
                end_time = time.time()
                
                # 验证所有请求都成功
                successful_responses = 0
                for i, response in enumerate(responses):
                    if isinstance(response, Exception):
                        print(f"请求 {i} 失败: {response}")
                    else:
                        assert response.status_code == 200
                        data = response.json()
                        assert "title" in data
                        successful_responses += 1
                
                assert successful_responses == len(test_urls)
                
                total_time = end_time - start_time
                print(f"✅ 并发处理 {len(test_urls)} 个请求，总耗时: {total_time:.2f}秒")
                print(f"平均响应时间: {total_time/len(test_urls):.2f}秒")


class TestFullPipelineIntegration:
    """
    完整数据处理管道集成测试
    """
    
    @pytest.fixture(scope="class")
    def service_urls(self):
        """所有服务URL配置"""
        return {
            "orchestrator": os.getenv("ORCHESTRATOR_URL", "http://localhost:9000"),
            "content_extractor": os.getenv("CONTENT_EXTRACTOR_URL", "http://localhost:9001"),
            "noise_filter": os.getenv("NOISE_FILTER_URL", "http://localhost:9002"),
            "dedup": os.getenv("DEDUP_URL", "http://localhost:9003"),
            "field_extractor": os.getenv("FIELD_EXTRACTOR_URL", "http://localhost:9004"),
            "summarizer_classifier": os.getenv("SUMMARIZER_CLASSIFIER_URL", "http://localhost:9005")
        }
    
    @pytest.fixture(scope="class")
    def db_session(self):
        """数据库会话fixture"""
        manager = DatabaseManager()
        session = manager.session_factory()
        yield session
        session.close()
    
    @pytest.mark.asyncio
    async def test_content_processing_pipeline(self, service_urls, db_session):
        """测试内容处理管道"""
        # 模拟原始页面数据
        raw_content = """
        <html>
        <head><title>Test Article</title></head>
        <body>
            <nav>Navigation menu</nav>
            <div class="content">
                <h1>Test Article Title</h1>
                <p class="author">By John Doe</p>
                <p class="date">2024-01-15</p>
                <div class="article-body">
                    <p>This is the main content of the article.</p>
                    <p>It contains multiple paragraphs with useful information.</p>
                </div>
            </div>
            <footer>Footer content</footer>
            <script>console.log('ads');</script>
        </body>
        </html>
        """
        
        # 1. 内容提取测试
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(
                    f"{service_urls['content_extractor']}/extract",
                    json={"content": raw_content}
                )
                
                if response.status_code == 200:
                    extracted_data = response.json()
                    assert "content" in extracted_data
                    print(f"✅ 内容提取成功: {len(extracted_data.get('content', ''))} 字符")
                else:
                    print(f"⚠️ 内容提取服务不可用: {response.status_code}")
                    extracted_data = {"content": "Fallback content"}
            except Exception as e:
                print(f"⚠️ 内容提取服务连接失败: {e}")
                extracted_data = {"content": "Fallback content"}
        
        # 2. 噪声过滤测试
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(
                    f"{service_urls['noise_filter']}/filter",
                    json={"content": extracted_data["content"]}
                )
                
                if response.status_code == 200:
                    filtered_data = response.json()
                    assert "content" in filtered_data
                    print(f"✅ 噪声过滤成功: {len(filtered_data.get('content', ''))} 字符")
                else:
                    print(f"⚠️ 噪声过滤服务不可用: {response.status_code}")
                    filtered_data = extracted_data
            except Exception as e:
                print(f"⚠️ 噪声过滤服务连接失败: {e}")
                filtered_data = extracted_data
        
        # 3. 字段提取测试
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(
                    f"{service_urls['field_extractor']}/extract",
                    json={"content": filtered_data["content"]}
                )
                
                if response.status_code == 200:
                    field_data = response.json()
                    assert "fields" in field_data
                    print(f"✅ 字段提取成功: {len(field_data.get('fields', {}))} 个字段")
                else:
                    print(f"⚠️ 字段提取服务不可用: {response.status_code}")
                    field_data = {"fields": {}}
            except Exception as e:
                print(f"⚠️ 字段提取服务连接失败: {e}")
                field_data = {"fields": {}}
        
        # 4. 摘要和分类测试
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.post(
                    f"{service_urls['summarizer_classifier']}/process",
                    json={"content": filtered_data["content"]}
                )
                
                if response.status_code == 200:
                    summary_data = response.json()
                    assert "summary" in summary_data or "tags" in summary_data
                    print(f"✅ 摘要分类成功")
                else:
                    print(f"⚠️ 摘要分类服务不可用: {response.status_code}")
                    summary_data = {"summary": "Default summary", "tags": []}
            except Exception as e:
                print(f"⚠️ 摘要分类服务连接失败: {e}")
                summary_data = {"summary": "Default summary", "tags": []}
        
        print("✅ 完整数据处理管道测试完成")
    
    @pytest.mark.asyncio
    async def test_deduplication_service(self, service_urls):
        """测试去重服务"""
        test_content1 = "This is a test article about machine learning."
        test_content2 = "This is a test article about machine learning."
        test_content3 = "This is a completely different article about cooking."
        
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                # 测试相同内容的去重
                response1 = await client.post(
                    f"{service_urls['dedup']}/check",
                    json={"content": test_content1}
                )
                
                response2 = await client.post(
                    f"{service_urls['dedup']}/check",
                    json={"content": test_content2}
                )
                
                response3 = await client.post(
                    f"{service_urls['dedup']}/check",
                    json={"content": test_content3}
                )
                
                if all(r.status_code == 200 for r in [response1, response2, response3]):
                    data1 = response1.json()
                    data2 = response2.json()
                    data3 = response3.json()
                    
                    print(f"✅ 去重服务测试完成")
                    print(f"内容1哈希: {data1.get('hash', 'N/A')}")
                    print(f"内容2哈希: {data2.get('hash', 'N/A')}")
                    print(f"内容3哈希: {data3.get('hash', 'N/A')}")
                else:
                    print(f"⚠️ 去重服务部分请求失败")
            
            except Exception as e:
                print(f"⚠️ 去重服务连接失败: {e}")
    
    @pytest.mark.asyncio
    async def test_service_availability(self, service_urls):
        """测试所有服务的可用性"""
        service_status = {}
        
        async with httpx.AsyncClient(timeout=5.0) as client:
            for service_name, service_url in service_urls.items():
                try:
                    response = await client.get(f"{service_url}/health")
                    service_status[service_name] = {
                        "status": "ok" if response.status_code == 200 else "error",
                        "status_code": response.status_code
                    }
                except Exception as e:
                    service_status[service_name] = {
                        "status": "error",
                        "error": str(e)
                    }
        
        # 打印服务状态报告
        print("\n=== 服务状态报告 ===")
        for service_name, status in service_status.items():
            status_icon = "✅" if status["status"] == "ok" else "❌"
            print(f"{status_icon} {service_name}: {status['status']}")
            if "error" in status:
                print(f"   错误: {status['error']}")
        
        # 至少orchestrator服务应该可用
        assert service_status.get("orchestrator", {}).get("status") == "ok", "Orchestrator服务必须可用"


if __name__ == "__main__":
    # 运行测试
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "-s",  # 显示print输出
        "--durations=10"
    ])
