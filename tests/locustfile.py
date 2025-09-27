#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JCrawlersystem 并发压力测试配置

使用 Locust 进行负载测试，测试内容:
1. Orchestrator 服务并发爬取能力
2. 各微服务的并发处理能力
3. 数据库并发写入性能
4. 系统整体负载能力
5. 错误率和响应时间监控

运行方式:
1. 安装依赖: pip install locust
2. 启动测试: locust -f locustfile.py --host=http://localhost:9000
3. 打开浏览器: http://localhost:8089
4. 设置用户数和启动速率开始测试
"""

import random
import time
import json
import os
from locust import HttpUser, task, between, events
from locust.exception import RescheduleTask
from typing import List, Dict, Any


class JCrawlerSystemUser(HttpUser):
    """
    JCrawler系统用户行为模拟
    """
    
    # 用户请求间隔时间（秒）
    wait_time = between(1, 3)
    
    def on_start(self):
        """用户开始时的初始化"""
        self.test_urls = [
            "https://example.com/page1",
            "https://blog.example.com/article1",
            "https://news.example.com/story1",
            "https://app.example.com/dashboard",
            "https://github.com/user/repo",
            "https://stackoverflow.com/questions/123",
            "https://medium.com/@user/article",
            "https://reddit.com/r/programming",
            "https://hackernews.ycombinator.com/item?id=123",
            "https://wikipedia.org/wiki/Machine_Learning"
        ]
        
        self.service_urls = {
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
    
    @task(10)
    def crawl_url(self):
        """主要任务：通过Orchestrator爬取URL"""
        url = random.choice(self.test_urls)
        
        with self.client.post(
            "/crawl",
            json={"url": url},
            catch_response=True,
            name="orchestrator_crawl"
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "title" in data and "content" in data:
                        response.success()
                    else:
                        response.failure(f"响应数据不完整: {data}")
                except json.JSONDecodeError:
                    response.failure("响应不是有效的JSON")
            elif response.status_code == 503:
                response.failure("服务暂时不可用")
            else:
                response.failure(f"HTTP错误: {response.status_code}")
    
    @task(3)
    def health_check(self):
        """健康检查任务"""
        with self.client.get(
            "/health",
            catch_response=True,
            name="orchestrator_health"
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if data.get("status") == "ok":
                        response.success()
                    else:
                        response.failure(f"健康检查失败: {data}")
                except json.JSONDecodeError:
                    response.failure("健康检查响应不是有效的JSON")
            else:
                response.failure(f"健康检查HTTP错误: {response.status_code}")
    
    @task(2)
    def database_stats(self):
        """数据库统计查询任务"""
        with self.client.get(
            "/database/stats",
            catch_response=True,
            name="database_stats"
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "total_pages" in data:
                        response.success()
                    else:
                        response.failure(f"统计数据不完整: {data}")
                except json.JSONDecodeError:
                    response.failure("统计响应不是有效的JSON")
            else:
                response.failure(f"统计查询HTTP错误: {response.status_code}")
    
    @task(1)
    def database_health(self):
        """数据库健康检查任务"""
        with self.client.get(
            "/database/health",
            catch_response=True,
            name="database_health"
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if data.get("database_connected") is True:
                        response.success()
                    else:
                        response.failure(f"数据库连接失败: {data}")
                except json.JSONDecodeError:
                    response.failure("数据库健康检查响应不是有效的JSON")
            else:
                response.failure(f"数据库健康检查HTTP错误: {response.status_code}")


class MicroserviceUser(HttpUser):
    """
    微服务直接测试用户
    """
    
    wait_time = between(0.5, 2)
    
    def on_start(self):
        """初始化微服务测试数据"""
        self.test_content = {
            "simple": "<html><body><h1>Simple Page</h1><p>Simple content</p></body></html>",
            "complex": """
            <html>
            <head><title>Complex Page</title></head>
            <body>
                <nav>Navigation</nav>
                <div class="content">
                    <h1>Article Title</h1>
                    <p class="meta">By Author | 2024-01-15</p>
                    <div class="article-body">
                        <p>This is a complex article with multiple paragraphs.</p>
                        <p>It contains various HTML elements and structures.</p>
                        <ul>
                            <li>List item 1</li>
                            <li>List item 2</li>
                        </ul>
                    </div>
                </div>
                <footer>Footer content</footer>
                <script>console.log('ads');</script>
            </body>
            </html>
            """,
            "noisy": """
            <html>
            <body>
                <div class="ads">Advertisement</div>
                <nav>Menu</nav>
                <div class="content">
                    <h1>Real Content</h1>
                    <p>This is the actual content we want to extract.</p>
                </div>
                <div class="sidebar">Sidebar content</div>
                <footer>Footer</footer>
            </body>
            </html>
            """
        }
        
        self.test_urls = [
            "https://example.com/test1",
            "https://blog.example.com/test2",
            "https://news.example.com/test3"
        ]
    
    @task(5)
    def test_content_extractor(self):
        """测试内容提取服务"""
        content = random.choice(list(self.test_content.values()))
        
        # 需要根据实际的微服务端口进行测试
        # 这里使用相对路径，需要在运行时指定正确的host
        with self.client.post(
            "/extract",
            json={"content": content},
            catch_response=True,
            name="content_extractor"
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "content" in data:
                        response.success()
                    else:
                        response.failure(f"内容提取响应不完整: {data}")
                except json.JSONDecodeError:
                    response.failure("内容提取响应不是有效的JSON")
            else:
                response.failure(f"内容提取HTTP错误: {response.status_code}")
    
    @task(3)
    def test_noise_filter(self):
        """测试噪声过滤服务"""
        content = self.test_content["noisy"]
        
        with self.client.post(
            "/filter",
            json={"content": content},
            catch_response=True,
            name="noise_filter"
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "content" in data:
                        response.success()
                    else:
                        response.failure(f"噪声过滤响应不完整: {data}")
                except json.JSONDecodeError:
                    response.failure("噪声过滤响应不是有效的JSON")
            else:
                response.failure(f"噪声过滤HTTP错误: {response.status_code}")
    
    @task(2)
    def test_dedup_service(self):
        """测试去重服务"""
        content = random.choice(list(self.test_content.values()))
        
        with self.client.post(
            "/check",
            json={"content": content},
            catch_response=True,
            name="dedup_service"
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "hash" in data or "is_duplicate" in data:
                        response.success()
                    else:
                        response.failure(f"去重服务响应不完整: {data}")
                except json.JSONDecodeError:
                    response.failure("去重服务响应不是有效的JSON")
            else:
                response.failure(f"去重服务HTTP错误: {response.status_code}")
    
    @task(1)
    def test_microservice_health(self):
        """测试微服务健康检查"""
        with self.client.get(
            "/health",
            catch_response=True,
            name="microservice_health"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"微服务健康检查HTTP错误: {response.status_code}")


class CrawlerServiceUser(HttpUser):
    """
    爬虫服务专用测试用户
    """
    
    wait_time = between(1, 4)  # 爬虫服务通常需要更长时间
    
    def on_start(self):
        """初始化爬虫测试数据"""
        self.test_urls = [
            "https://httpbin.org/html",
            "https://httpbin.org/json",
            "https://example.com",
            "https://httpbin.org/delay/1",
            "https://httpbin.org/status/200"
        ]
    
    @task(8)
    def test_crawler_scrape(self):
        """测试爬虫抓取功能"""
        url = random.choice(self.test_urls)
        
        with self.client.post(
            "/scrape",
            json={"url": url},
            catch_response=True,
            name="crawler_scrape",
            timeout=30  # 爬虫可能需要更长时间
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "content" in data or "html" in data:
                        response.success()
                    else:
                        response.failure(f"爬虫响应不完整: {data}")
                except json.JSONDecodeError:
                    response.failure("爬虫响应不是有效的JSON")
            elif response.status_code == 408:  # 超时
                response.failure("爬虫请求超时")
            else:
                response.failure(f"爬虫HTTP错误: {response.status_code}")
    
    @task(2)
    def test_crawler_health(self):
        """测试爬虫服务健康检查"""
        with self.client.get(
            "/health",
            catch_response=True,
            name="crawler_health"
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"爬虫健康检查HTTP错误: {response.status_code}")


# 事件监听器
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """测试开始时的回调"""
    print("\n=== JCrawler系统负载测试开始 ===")
    print(f"目标主机: {environment.host}")
    print(f"用户类: {environment.user_classes}")
    print("测试内容: Orchestrator服务、微服务、数据库")
    print("="*50)


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """测试结束时的回调"""
    print("\n=== JCrawler系统负载测试结束 ===")
    print("请查看Locust Web界面获取详细测试报告")
    print("="*50)


@events.request_success.add_listener
def on_request_success(request_type, name, response_time, response_length, **kwargs):
    """请求成功时的回调"""
    # 记录慢请求
    if response_time > 5000:  # 超过5秒的请求
        print(f"⚠️ 慢请求警告: {name} 耗时 {response_time}ms")


@events.request_failure.add_listener
def on_request_failure(request_type, name, response_time, response_length, exception, **kwargs):
    """请求失败时的回调"""
    print(f"❌ 请求失败: {name} - {exception}")


if __name__ == "__main__":
    # 直接运行此文件时的配置
    import subprocess
    import sys
    
    print("JCrawler系统负载测试")
    print("="*30)
    print("可用的测试场景:")
    print("1. 完整系统测试 (推荐)")
    print("2. 仅Orchestrator测试")
    print("3. 仅微服务测试")
    print("4. 仅爬虫服务测试")
    print()
    
    choice = input("请选择测试场景 (1-4): ").strip()
    
    if choice == "1":
        # 完整系统测试
        cmd = [
            "locust",
            "-f", __file__,
            "--host=http://localhost:9000",
            "--users=10",
            "--spawn-rate=2",
            "--run-time=60s",
            "--headless",
            "--html=test_report.html"
        ]
    elif choice == "2":
        # 仅Orchestrator测试
        cmd = [
            "locust",
            "-f", __file__,
            "JCrawlerSystemUser",
            "--host=http://localhost:9000",
            "--users=5",
            "--spawn-rate=1",
            "--run-time=30s",
            "--headless",
            "--html=orchestrator_report.html"
        ]
    elif choice == "3":
        # 仅微服务测试
        service_port = input("请输入微服务端口 (如9001): ").strip() or "9001"
        cmd = [
            "locust",
            "-f", __file__,
            "MicroserviceUser",
            f"--host=http://localhost:{service_port}",
            "--users=3",
            "--spawn-rate=1",
            "--run-time=30s",
            "--headless",
            "--html=microservice_report.html"
        ]
    elif choice == "4":
        # 仅爬虫服务测试
        crawler_port = input("请输入爬虫服务端口 (如9010): ").strip() or "9010"
        cmd = [
            "locust",
            "-f", __file__,
            "CrawlerServiceUser",
            f"--host=http://localhost:{crawler_port}",
            "--users=2",
            "--spawn-rate=1",
            "--run-time=60s",
            "--headless",
            "--html=crawler_report.html"
        ]
    else:
        print("无效选择，启动Web界面模式")
        cmd = [
            "locust",
            "-f", __file__,
            "--host=http://localhost:9000"
        ]
    
    print(f"\n执行命令: {' '.join(cmd)}")
    print("启动测试...\n")
    
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"测试执行失败: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n测试被用户中断")
        sys.exit(0)







