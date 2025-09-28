import pytest
import asyncio
import os
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.deepseek_agent import DeepSeekAgent, decide_crawler, cleanup_or_fallback, finalize_output

# 测试客户端
client = TestClient(app)

class TestDeepSeekIntegration:
    """测试 DeepSeek API 集成功能"""
    
    def setup_method(self):
        """每个测试方法执行前的设置"""
        # 设置测试环境变量
        os.environ["DEEPSEEK_API_KEY"] = "test_api_key"
        
    def teardown_method(self):
        """每个测试方法执行后的清理"""
        # 清理环境变量
        if "DEEPSEEK_API_KEY" in os.environ:
            del os.environ["DEEPSEEK_API_KEY"]
    
    def test_decide_crawler_success(self):
        """测试 DeepSeek 爬虫决策功能 - 成功场景"""
        test_url = "https://news.example.com/article/123"
        expected_service = "scrapy"
        
        with patch('app.deepseek_agent.DeepSeekAgent.call_deepseek') as mock_call:
            mock_call.return_value = f"根据URL分析，推荐使用 {expected_service} 爬虫服务。"
            
            result = decide_crawler(test_url)
            assert result == expected_service
            mock_call.assert_called_once()
    
    def test_decide_crawler_failure(self):
        """测试 DeepSeek 爬虫决策功能 - 失败场景"""
        test_url = "https://example.com"
        
        with patch('app.deepseek_agent.DeepSeekAgent.call_deepseek') as mock_call:
            mock_call.return_value = ""  # 模拟 API 调用失败
            
            result = decide_crawler(test_url)
            assert result == "scrapy"  # 应该返回默认服务
    
    def test_cleanup_or_fallback_success(self):
        """测试 DeepSeek 文本清理功能 - 成功场景"""
        test_text = "这是一段包含噪音的文本内容，需要清理。广告内容。正文内容。"
        expected_clean_text = "这是一段正文内容。"
        
        with patch('app.deepseek_agent.DeepSeekAgent.call_deepseek') as mock_call:
            mock_call.return_value = expected_clean_text
            
            result = cleanup_or_fallback(test_text)
            assert result == expected_clean_text
            mock_call.assert_called_once()
    
    def test_cleanup_or_fallback_failure(self):
        """测试 DeepSeek 文本清理功能 - 失败场景"""
        test_text = "测试文本"
        
        with patch('app.deepseek_agent.DeepSeekAgent.call_deepseek') as mock_call:
            mock_call.return_value = ""  # 模拟 API 调用失败
            
            result = cleanup_or_fallback(test_text)
            assert result == test_text  # 应该返回原始文本
    
    def test_finalize_output_success(self):
        """测试 DeepSeek 摘要和标签生成功能 - 成功场景"""
        test_text = "这是一篇关于人工智能技术发展的文章，讨论了机器学习和深度学习的最新进展。"
        
        expected_response = {
            "summary": "文章讨论了人工智能技术的最新发展，重点介绍了机器学习和深度学习领域的进展。",
            "tags": ["人工智能", "机器学习", "深度学习", "技术"]
        }
        
        with patch('app.deepseek_agent.DeepSeekAgent.call_deepseek') as mock_call:
            import json
            mock_call.return_value = json.dumps(expected_response)
            
            result = finalize_output(test_text)
            assert result is not None
            assert "summary" in result
            assert "tags" in result
            assert isinstance(result["tags"], list)
            assert result["summary"] == expected_response["summary"]
            assert result["tags"] == expected_response["tags"]
            mock_call.assert_called_once()
    
    def test_finalize_output_failure(self):
        """测试 DeepSeek 摘要和标签生成功能 - 失败场景"""
        test_text = "测试文本"
        
        with patch('app.deepseek_agent.DeepSeekAgent.call_deepseek') as mock_call:
            mock_call.return_value = ""  # 模拟 API 调用失败
            
            result = finalize_output(test_text)
            assert result is not None
            assert "summary" in result
            assert "tags" in result
            assert result["tags"] == ["未分类"]

class TestCrawlEndpointIntegration:
    """测试爬虫端点的 DeepSeek 集成"""
    
    def setup_method(self):
        """每个测试方法执行前的设置"""
        os.environ["DEEPSEEK_API_KEY"] = "test_api_key"
    
    def teardown_method(self):
        """每个测试方法执行后的清理"""
        if "DEEPSEEK_API_KEY" in os.environ:
            del os.environ["DEEPSEEK_API_KEY"]
    
    @patch('app.router.check_service_health')
    @patch('app.router.decide_crawler')
    @patch('app.router.call_service_with_retry')
    @patch('app.router.DatabaseOperations.save_raw_page')
    @patch('app.router.process_cleaning_pipeline')
    def test_crawl_with_deepseek_service_selection(self, mock_process_cleaning, mock_save_page, mock_call_service, mock_decide_crawler, mock_health_check):
        """测试爬虫端点使用 DeepSeek 进行服务选择"""
        # 设置模拟返回值
        mock_decide_crawler.return_value = "scrapy"
        mock_health_check.return_value = True
        mock_call_service.return_value = ({
            "title": "测试标题",
            "content": "测试内容",
            "html": "<html>测试HTML</html>",
            "simhash": "test_hash"
        }, None)
        
        # 模拟数据库保存
        mock_page = MagicMock()
        mock_page.id = 123
        mock_save_page.return_value = mock_page
        
        # 模拟清理流水线（异步函数）
        mock_process_cleaning.return_value = None
        
        # 发送请求
        response = client.post("/crawl", json={"url": "https://example.com"})
        
        # 验证响应
        assert response.status_code == 200
        data = response.json()
        assert "scheduler_info" in data
        assert data["scheduler_info"]["selected_service"] == "scrapy"
        
        # 验证 DeepSeek 被调用
        mock_decide_crawler.assert_called_once_with("https://example.com")

class TestCleaningPipelineIntegration:
    """测试清理流水线的 DeepSeek 集成"""
    
    def setup_method(self):
        """每个测试方法执行前的设置"""
        os.environ["DEEPSEEK_API_KEY"] = "test_api_key"
    
    def teardown_method(self):
        """每个测试方法执行后的清理"""
        if "DEEPSEEK_API_KEY" in os.environ:
            del os.environ["DEEPSEEK_API_KEY"]
    
    def test_cleanup_or_fallback_integration(self):
        """测试 cleanup_or_fallback 函数集成"""
        test_text = "这是一段包含噪音的文本内容，需要清理。"
        
        with patch('app.deepseek_agent.DeepSeekAgent.call_deepseek') as mock_call:
            mock_call.return_value = "清理后的文本内容"
            
            from app.router import cleanup_or_fallback
            result = cleanup_or_fallback(test_text)
            
            assert result == "清理后的文本内容"
            mock_call.assert_called_once()
    
    def test_finalize_output_integration(self):
        """测试 finalize_output 函数集成"""
        test_text = "这是一段测试文本内容。"
        
        expected_result = {
            "summary": "测试摘要",
            "tags": ["测试", "标签"]
        }
        
        with patch('app.deepseek_agent.DeepSeekAgent.call_deepseek') as mock_call:
            import json
            mock_call.return_value = json.dumps(expected_result)
            
            from app.router import finalize_output
            result = finalize_output(test_text)
            
            assert result == expected_result
            mock_call.assert_called_once()

class TestDeepSeekAgent:
    """测试 DeepSeekAgent 类"""
    
    def setup_method(self):
        """每个测试方法执行前的设置"""
        os.environ["DEEPSEEK_API_KEY"] = "test_api_key"
        self.agent = DeepSeekAgent()
    
    def teardown_method(self):
        """每个测试方法执行后的清理"""
        if "DEEPSEEK_API_KEY" in os.environ:
            del os.environ["DEEPSEEK_API_KEY"]
    
    def test_agent_initialization(self):
        """测试 DeepSeekAgent 初始化"""
        assert self.agent.api_key == "test_api_key"
        assert self.agent.api_url == "https://api.deepseek.com/v1/chat/completions"
    
    def test_agent_initialization_without_api_key(self):
        """测试没有 API Key 时的初始化"""
        del os.environ["DEEPSEEK_API_KEY"]
        
        # DeepSeekAgent 不会抛出异常，只是记录警告
        agent = DeepSeekAgent()
        assert agent.api_key is None
    
    @patch('requests.post')
    def test_call_deepseek_success(self, mock_post):
        """测试 DeepSeek API 调用成功"""
        # 模拟成功响应
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{
                "message": {
                    "content": "测试响应"
                }
            }]
        }
        mock_post.return_value = mock_response
        
        result = self.agent.call_deepseek("系统提示", "测试消息")
        
        assert result == "测试响应"
        mock_post.assert_called_once()
    
    @patch('requests.post')
    def test_call_deepseek_failure(self, mock_post):
        """测试 DeepSeek API 调用失败"""
        # 模拟失败响应
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_post.return_value = mock_response
        
        result = self.agent.call_deepseek("系统提示", "测试消息")
        
        assert result == ""
        mock_post.assert_called_once()
    
    @patch('requests.post')
    def test_call_deepseek_exception(self, mock_post):
        """测试 DeepSeek API 调用异常"""
        # 模拟网络异常
        mock_post.side_effect = Exception("网络错误")
        
        result = self.agent.call_deepseek("系统提示", "测试消息")
        
        assert result == ""
        mock_post.assert_called_once()

if __name__ == "__main__":
    pytest.main(["-v", __file__])