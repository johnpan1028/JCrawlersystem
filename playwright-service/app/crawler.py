from playwright.async_api import async_playwright, Browser, Page
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class PlaywrightCrawler:
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.playwright = None
    
    async def start_browser(self):
        """启动 headless Chromium 浏览器"""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=True,
                args=['--no-sandbox', '--disable-dev-shm-usage']
            )
            logger.info("Playwright 浏览器启动成功")
        except Exception as e:
            logger.error(f"浏览器启动失败: {e}")
            raise
    
    async def close_browser(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()
            logger.info("浏览器已关闭")
        if self.playwright:
            await self.playwright.stop()
            logger.info("Playwright 已停止")
    
    async def crawl_page(self, url: str) -> dict:
        """爬取页面内容"""
        if not self.browser:
            # 模拟模式：返回模拟数据
            logger.info(f"模拟模式：爬取页面 {url}")
            return {
                'url': url,
                'title': f"模拟标题 - {url}",
                'content': f"这是 {url} 的模拟内容。在实际环境中，这里会显示从页面提取的真实内容。"
            }
        
        try:
            page = await self.browser.new_page()
            
            # 访问页面
            await page.goto(url, wait_until='networkidle')
            
            # 获取页面标题
            title = await page.title()
            
            # 获取页面内容（提取所有 p 标签的文本）
            content_elements = await page.query_selector_all('p')
            content_list = []
            for element in content_elements:
                text = await element.text_content()
                if text and text.strip():
                    content_list.append(text.strip())
            
            content = '\n'.join(content_list)
            
            await page.close()
            
            logger.info(f"页面爬取成功: {url}")
            return {
                'url': url,
                'title': title,
                'content': content
            }
            
        except Exception as e:
            logger.error(f"爬取页面失败: {url}, 错误: {e}")
            raise
    
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.start_browser()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close_browser()

# 全局爬虫实例
crawler = PlaywrightCrawler()