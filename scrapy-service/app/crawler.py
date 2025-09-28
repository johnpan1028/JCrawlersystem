import asyncio
import logging
from datetime import datetime
from typing import Optional
import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from scrapy.http import Request
from multiprocessing import Process, Queue
import os
import sys

from models import CrawlResult
from db import save_raw_page

logger = logging.getLogger(__name__)

class BasicSpider(scrapy.Spider):
    """基础爬虫类"""
    name = 'basic_spider'
    
    def __init__(self, url=None, result_queue=None, *args, **kwargs):
        super(BasicSpider, self).__init__(*args, **kwargs)
        self.start_urls = [url] if url else []
        self.result_queue = result_queue
        self.result_data = None
    
    def parse(self, response):
        """解析页面内容"""
        try:
            # 提取标题
            title = response.css('title::text').get()
            if title:
                title = title.strip()
            else:
                title = ""
            
            # 提取页面文本内容
            content_parts = []
            
            # 提取p标签内容
            p_texts = response.css('p::text').getall()
            for text in p_texts:
                text = text.strip()
                if text:
                    content_parts.append(text)
            
            # 如果没有p标签内容，尝试提取其他文本
            if not content_parts:
                # 提取h1-h6标签内容
                heading_texts = response.css('h1::text, h2::text, h3::text, h4::text, h5::text, h6::text').getall()
                for text in heading_texts:
                    text = text.strip()
                    if text:
                        content_parts.append(text)
                
                # 提取div标签内的直接文本
                div_texts = response.css('div::text').getall()
                for text in div_texts:
                    text = text.strip()
                    if text and len(text) > 10:  # 只保留较长的文本
                        content_parts.append(text)
                
                # 如果还是没有内容，提取body内的所有文本
                if not content_parts:
                    body_text = response.css('body *::text').getall()
                    for text in body_text:
                        text = text.strip()
                        if text and len(text) > 5:  # 只保留有意义的文本
                            content_parts.append(text)
            
            # 拼接所有文本内容，限制总长度
            content = " ".join(content_parts[:10]) if content_parts else "No content found"
            
            # 创建结果数据
            self.result_data = {
                "url": response.url,
                "title": title,
                "content": content,
                "html": response.text,
                "source": "scrapy",
                "timestamp": datetime.utcnow(),
                "content_raw": response.text,
                "fetched_at": datetime.utcnow(),
                "page_metadata": {"title": title, "content": content},
                "status": "success"
            }
            
            # 如果有队列，将结果放入队列
            if self.result_queue:
                self.result_queue.put(self.result_data)
            
            logger.info(f"Successfully crawled: {response.url}")
            
        except Exception as e:
            logger.error(f"Error parsing {response.url}: {e}")
            error_data = {
                "error": f"Failed to parse page: {str(e)}"
            }
            if self.result_queue:
                self.result_queue.put(error_data)

def run_spider_process(url: str, result_queue: Queue):
    """在独立进程中运行爬虫"""
    try:
        # 配置Scrapy设置
        settings = {
            'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'ROBOTSTXT_OBEY': False,
            'DOWNLOAD_TIMEOUT': 30,
            'RETRY_TIMES': 2,
            'CONCURRENT_REQUESTS': 1,
            'DOWNLOAD_DELAY': 1,
            'LOG_LEVEL': 'WARNING',
            'TELNETCONSOLE_ENABLED': False,
        }
        
        # 创建爬虫进程
        process = CrawlerProcess(settings)
        
        # 添加爬虫
        process.crawl(BasicSpider, url=url, result_queue=result_queue)
        
        # 启动爬虫
        process.start()
        
    except Exception as e:
        logger.error(f"Spider process error: {e}")
        result_queue.put({"error": f"Spider process failed: {str(e)}"})

async def crawl_page(url: str) -> Optional[CrawlResult]:
    """爬取页面内容"""
    try:
        # 验证URL
        if not url or not url.startswith(("http://", "https://")):
            raise ValueError("Invalid URL format")
        
        # 创建结果队列
        result_queue = Queue()
        
        # 在独立进程中运行爬虫
        spider_process = Process(
            target=run_spider_process,
            args=(url, result_queue)
        )
        
        spider_process.start()
        
        # 等待爬虫完成，最多等待60秒
        spider_process.join(timeout=60)
        
        if spider_process.is_alive():
            spider_process.terminate()
            spider_process.join()
            raise TimeoutError("Spider process timeout")
        
        # 获取结果
        if not result_queue.empty():
            result_data = result_queue.get()
            
            # 检查是否有错误
            if "error" in result_data:
                raise Exception(result_data["error"])
            
            # 保存到数据库
            await save_raw_page(result_data)
            
            # 返回结果
            return CrawlResult(**result_data)
        else:
            raise Exception("No result returned from spider")
            
    except Exception as e:
        logger.error(f"Crawl error for URL {url}: {e}")
        raise

def validate_url(url: str) -> bool:
    """验证URL格式"""
    if not url:
        return False
    
    if not url.startswith(("http://", "https://")):
        return False
    
    # 简单的URL格式检查
    try:
        from urllib.parse import urlparse
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False