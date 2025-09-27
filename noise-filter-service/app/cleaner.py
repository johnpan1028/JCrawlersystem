import justext
import logging
from typing import Optional
from lxml import html

logger = logging.getLogger(__name__)

class TextCleaner:
    """使用 jusText 进行文本清理的类"""
    
    def __init__(self):
        """初始化文本清理器"""
        # jusText 支持的语言列表，使用英文停用词（适用于多语言文本）
        try:
            self.stoplist = justext.get_stoplist("English")
        except ValueError:
            # 如果没有可用的停用词列表，使用空集合
            self.stoplist = set()
        
    def clean_text(self, html_content: str) -> str:
        """清理 HTML 内容，去除噪音，只保留正文
        
        Args:
            html_content: 包含 HTML 标签的原始文本内容
            
        Returns:
            清理后的纯文本内容
        """
        try:
            if not html_content or not html_content.strip():
                return ""
            
            # 如果输入不是 HTML 格式，先包装成 HTML
            if not html_content.strip().startswith('<'):
                html_content = f"<html><body><p>{html_content}</p></body></html>"
            
            # 使用 jusText 提取正文
            paragraphs = justext.justext(
                html_content,
                self.stoplist,
                length_low=70,      # 短段落阈值
                length_high=200,    # 长段落阈值
                stopwords_low=0.30, # 停用词低阈值
                stopwords_high=0.32, # 停用词高阈值
                max_link_density=0.2, # 最大链接密度
                max_heading_distance=200, # 最大标题距离
                no_headings=False   # 是否包含标题
            )
            
            # 提取被标记为正文的段落
            good_paragraphs = []
            for paragraph in paragraphs:
                if not paragraph.is_boilerplate:
                    # 清理段落文本
                    text = paragraph.text.strip()
                    if text and len(text) > 10:  # 过滤太短的段落
                        good_paragraphs.append(text)
            
            # 合并段落
            result = '\n\n'.join(good_paragraphs)
            
            # 如果没有提取到内容，尝试备用方法
            if not result.strip():
                result = self._fallback_clean(html_content)
            
            logger.info(f"Successfully cleaned text, extracted {len(result)} characters")
            return result
            
        except Exception as e:
            logger.error(f"Error cleaning text: {str(e)}")
            # 如果 jusText 失败，使用备用清理方法
            return self._fallback_clean(html_content)
    
    def _fallback_clean(self, html_content: str) -> str:
        """备用文本清理方法
        
        当 jusText 失败时使用的简单清理方法
        """
        try:
            # 使用 lxml 解析 HTML 并提取文本
            doc = html.fromstring(html_content)
            
            # 移除脚本和样式标签
            for element in doc.xpath('//script | //style | //noscript'):
                element.getparent().remove(element)
            
            # 提取文本内容
            text = doc.text_content()
            
            # 清理空白字符
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            result = '\n'.join(lines)
            
            logger.info("Used fallback cleaning method")
            return result
            
        except Exception as e:
            logger.error(f"Fallback cleaning failed: {str(e)}")
            # 最后的备用方案：直接返回原文本（去除 HTML 标签）
            import re
            clean_text = re.sub(r'<[^>]+>', '', html_content)
            return clean_text.strip()
    
    def get_text_stats(self, text: str) -> dict:
        """获取文本统计信息
        
        Args:
            text: 要分析的文本
            
        Returns:
            包含文本统计信息的字典
        """
        if not text:
            return {
                "character_count": 0,
                "word_count": 0,
                "paragraph_count": 0,
                "line_count": 0
            }
        
        paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        words = text.split()
        
        return {
            "character_count": len(text),
            "word_count": len(words),
            "paragraph_count": len(paragraphs),
            "line_count": len(lines)
        }