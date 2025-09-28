#!/usr/bin/env python3
"""
测试 decide_crawler 函数的集成测试
验证 playwright-service /scout 接口集成和 DeepSeek 推荐功能
"""

import pytest
import requests
import json
from unittest.mock import patch, MagicMock
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.deepseek_agent import DeepSeekAgent, decide_crawler

class TestDecideCrawler:
    """测试 decide_crawler 函数"""
    
    def setup_method(self):
        """测试前的设置"""
        self.agent = DeepSeekAgent()
        self.test_url = "https://www.example.com"
        self.valid_services = {"colly", "scrapy", "crawlee", "playwright"}
    
    @patch('app.deepseek_agent.DeepSeekAgent.call_deepseek')
    @patch('app.deepseek_agent.DeepSeekAgent._call_scout_service')
    def test_decide_crawler_with_scout_success(self, mock_scout, mock_deepseek):
        """测试 scout 接口调用成功的情况"""
        # 模拟 scout 接口返回的数据
        mock_scout.return_value = {
            "title": "Example Domain",
            "content_type": "text/html",
            "html_size": 1256,
            "script_count": 0,
            "html_snippet": "<html><head><title>Example Domain</title></head><body><h1>Example Domain</h1><p>This domain is for use in illustrative examples.</p></body></html>"
        }
        
        # 模拟 DeepSeek API 返回
        mock_deepseek.return_value = "colly"
        
        # 执行测试
        result = self.agent.decide_crawler(self.test_url)
        
        # 验证结果
        assert result in self.valid_services
        assert result == "colly"
        
        # 验证调用次数
        mock_scout.assert_called_once_with(self.test_url)
        mock_deepseek.assert_called_once()
        
        # 验证 DeepSeek 调用参数包含 scout 数据
        deepseek_call_args = mock_deepseek.call_args
        user_text = deepseek_call_args[0][1]  # 第二个参数是 user_text
        assert "Example Domain" in user_text
        assert "1256 字节" in user_text
        assert "0 个" in user_text
    
    @patch('app.deepseek_agent.DeepSeekAgent.call_deepseek')
    @patch('app.deepseek_agent.DeepSeekAgent._call_scout_service')
    def test_decide_crawler_scout_failure_fallback(self, mock_scout, mock_deepseek):
        """测试 scout 接口失败时的回退逻辑"""
        # 模拟 scout 接口失败
        mock_scout.return_value = None
        
        # 模拟 DeepSeek API 成功返回
        mock_deepseek.return_value = "scrapy"
        
        # 执行测试
        result = self.agent.decide_crawler(self.test_url)
        
        # 验证结果
        assert result in self.valid_services
        assert result == "scrapy"
        
        # 验证调用次数
        mock_scout.assert_called_once_with(self.test_url)
        mock_deepseek.assert_called_once()
        
        # 验证 DeepSeek 调用参数使用了回退逻辑（只包含URL）
        deepseek_call_args = mock_deepseek.call_args
        user_text = deepseek_call_args[0][1]
        assert self.test_url in user_text
        assert "页面标题" not in user_text  # 确认没有scout数据
    
    @patch('app.deepseek_agent.DeepSeekAgent.call_deepseek')
    @patch('app.deepseek_agent.DeepSeekAgent._call_scout_service')
    def test_decide_crawler_deepseek_invalid_response(self, mock_scout, mock_deepseek):
        """测试 DeepSeek 返回无效响应时的默认处理"""
        # 模拟 scout 接口成功
        mock_scout.return_value = {
            "title": "Test Page",
            "content_type": "text/html",
            "html_size": 2000,
            "script_count": 5,
            "html_snippet": "<html>...</html>"
        }
        
        # 模拟 DeepSeek 返回无效服务名
        mock_deepseek.return_value = "invalid_service"
        
        # 执行测试
        result = self.agent.decide_crawler(self.test_url)
        
        # 验证返回默认服务
        assert result == "scrapy"
    
    @patch('app.deepseek_agent.DeepSeekAgent.call_deepseek')
    @patch('app.deepseek_agent.DeepSeekAgent._call_scout_service')
    def test_decide_crawler_all_services_valid(self, mock_scout, mock_deepseek):
        """测试所有有效服务名的识别"""
        # 模拟 scout 接口成功
        mock_scout.return_value = {
            "title": "Test Page",
            "content_type": "text/html",
            "html_size": 1500,
            "script_count": 3,
            "html_snippet": "<html>...</html>"
        }
        
        # 测试每个有效服务
        for service in self.valid_services:
            mock_deepseek.return_value = service
            
            result = self.agent.decide_crawler(self.test_url)
            assert result == service
    
    def test_decide_crawler_convenience_function(self):
        """测试便捷函数"""
        with patch.object(DeepSeekAgent, 'decide_crawler', return_value='playwright') as mock_method:
            result = decide_crawler(self.test_url)
            assert result == 'playwright'
            mock_method.assert_called_once_with(self.test_url)
    
    @patch('app.deepseek_agent.DeepSeekAgent.call_deepseek')
    @patch('app.deepseek_agent.DeepSeekAgent._call_scout_service')
    def test_scout_service_timeout(self, mock_scout, mock_deepseek):
        """测试 scout 服务超时的情况"""
        # 模拟 scout 接口超时（返回None）
        mock_scout.return_value = None
        
        # 模拟 DeepSeek 成功返回
        mock_deepseek.return_value = "crawlee"
        
        result = self.agent.decide_crawler(self.test_url)
        
        # 验证即使 scout 超时，仍能返回有效结果
        assert result in self.valid_services
        assert result == "crawlee"
    
    @patch('app.deepseek_agent.DeepSeekAgent.call_deepseek')
    @patch('app.deepseek_agent.DeepSeekAgent._call_scout_service')
    def test_scout_data_integration_in_prompt(self, mock_scout, mock_deepseek):
        """测试 scout 数据是否正确集成到 DeepSeek 提示中"""
        # 模拟 scout 接口返回特定数据
        mock_scout.return_value = {
            "title": "JavaScript Heavy Site",
            "content_type": "text/html",
            "html_size": 5000,
            "script_count": 15,
            "html_snippet": "<script>lots of js</script>"
        }
        
        # 模拟 DeepSeek API 返回
        mock_deepseek.return_value = "playwright"
        
        result = self.agent.decide_crawler(self.test_url)
        
        # 验证结果
        assert result == "playwright"
        
        # 验证 DeepSeek 调用中包含了 scout 数据
        mock_deepseek.assert_called_once()
        deepseek_call_args = mock_deepseek.call_args
        user_message = deepseek_call_args[0][1]  # 第二个参数是 user_text
        
        # 检查 scout 数据是否包含在用户消息中
        assert "JavaScript Heavy Site" in user_message
        assert "15 个" in user_message  # 脚本数量
        assert "5000 字节" in user_message  # HTML大小
        assert "lots of js" in user_message  # HTML片段

if __name__ == "__main__":
    pytest.main([__file__, "-v"])