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
        """爬取页面内容 - 强制真实浏览器模式"""
        if not self.browser:
            logger.error("Browser not initialized - Playwright service requires real browser")
            raise RuntimeError("Playwright browser is not available - service startup failed")

        try:
            page = await self.browser.new_page()
            
            # 设置更长的超时时间和更严格的等待条件
            await page.goto(url, wait_until='networkidle', timeout=30000)

            title = await page.title()
            
            # 提取更完整的内容
            content_elements = await page.query_selector_all('p, div, article, section')
            content_list = []
            for element in content_elements:
                text = await element.text_content()
                if text and text.strip() and len(text.strip()) > 10:
                    content_list.append(text.strip())

            content = '\n'.join(content_list)
            html = await page.content()
            await page.close()

            logger.info(f"页面爬取成功: {url}")
            return {
                'url': url,
                'title': title,
                'content': content,
                'html': html
            }

        except Exception as e:
            logger.error(f"爬取页面失败: {url}, 错误: {e}")
            raise RuntimeError(f"Failed to crawl page with real browser: {str(e)}")

    async def __aenter__(self):
        """异步上下文管理器入口"""
        await self.start_browser()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        await self.close_browser()

# 全局爬虫实例
crawler = PlaywrightCrawler()