import logging
from typing import Optional
from newspaper import Article
from urllib.parse import urljoin, urlparse
import re
from .models import CleanRequest, CleanResponse

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContentExtractor:
    """内容提取器类"""
    
    def __init__(self):
        self.tool_name = "newspaper3k"
    
    def extract_content(self, request: CleanRequest) -> CleanResponse:
        """
        从 HTML 内容中提取结构化信息
        
        Args:
            request: 包含 URL 和 HTML 内容的请求对象
            
        Returns:
            CleanResponse: 提取的结构化内容
            
        Raises:
            Exception: 当内容提取失败时抛出异常
        """
        try:
            logger.info(f"开始提取内容，URL: {request.url}")
            
            # 创建 Article 对象
            article = Article(request.url)
            
            # 设置 HTML 内容
            article.set_html(request.raw_html)
            
            # 解析文章
            article.parse()
            
            # 提取标题
            title = self._extract_title(article, request.raw_html)
            
            # 提取正文
            clean_text = self._extract_text(article)
            
            # 提取主图
            image_url = self._extract_image(article, request.url)
            
            logger.info(f"内容提取成功，标题: {title[:50]}...")
            
            return CleanResponse(
                url=request.url,
                title=title,
                clean_text=clean_text,
                image=image_url,
                tool=self.tool_name
            )
            
        except Exception as e:
            logger.error(f"内容提取失败: {str(e)}")
            raise Exception(f"内容提取失败: {str(e)}")
    
    def _extract_title(self, article: Article, raw_html: str) -> str:
        """
        提取文章标题
        
        Args:
            article: Newspaper3k Article 对象
            raw_html: 原始 HTML 内容
            
        Returns:
            str: 提取的标题
        """
        # 优先使用 newspaper3k 提取的标题
        if article.title and article.title.strip():
            return article.title.strip()
        
        # 备用方案：从 HTML 中提取 title 标签
        title_match = re.search(r'<title[^>]*>([^<]+)</title>', raw_html, re.IGNORECASE)
        if title_match:
            return title_match.group(1).strip()
        
        # 备用方案：从 h1 标签提取
        h1_match = re.search(r'<h1[^>]*>([^<]+)</h1>', raw_html, re.IGNORECASE)
        if h1_match:
            return h1_match.group(1).strip()
        
        return "未找到标题"
    
    def _extract_text(self, article: Article) -> str:
        """
        提取文章正文
        
        Args:
            article: Newspaper3k Article 对象
            
        Returns:
            str: 提取的正文内容
        """
        if article.text and article.text.strip():
            # 清理文本，移除多余的空白字符
            clean_text = re.sub(r'\s+', ' ', article.text.strip())
            return clean_text
        
        return "未找到正文内容"
    
    def _extract_image(self, article: Article, base_url: str) -> Optional[str]:
        """
        提取文章主图
        
        Args:
            article: Newspaper3k Article 对象
            base_url: 基础 URL，用于处理相对路径
            
        Returns:
            Optional[str]: 图片 URL，如果没有找到则返回 None
        """
        # 优先使用 newspaper3k 提取的主图
        if article.top_image:
            return self._normalize_url(article.top_image, base_url)
        
        # 备用方案：从文章图片列表中选择第一张
        if article.images:
            for img_url in article.images:
                if img_url and self._is_valid_image_url(img_url):
                    return self._normalize_url(img_url, base_url)
        
        return None
    
    def _normalize_url(self, url: str, base_url: str) -> str:
        """
        标准化 URL，处理相对路径
        
        Args:
            url: 原始 URL
            base_url: 基础 URL
            
        Returns:
            str: 标准化后的 URL
        """
        if not url:
            return url
        
        # 如果是完整的 URL，直接返回
        if url.startswith(('http://', 'https://')):
            return url
        
        # 处理相对路径
        return urljoin(base_url, url)
    
    def _is_valid_image_url(self, url: str) -> bool:
        """
        检查是否为有效的图片 URL
        
        Args:
            url: 图片 URL
            
        Returns:
            bool: 是否为有效的图片 URL
        """
        if not url:
            return False
        
        # 检查文件扩展名
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']
        url_lower = url.lower()
        
        for ext in image_extensions:
            if ext in url_lower:
                return True
        
        return False


# 创建全局提取器实例
extractor = ContentExtractor()