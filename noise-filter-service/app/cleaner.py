import justext
import logging
import re
from typing import Optional, List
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
        
        # 广告和噪声关键词模式
        self.ad_patterns = [
            r'(?i)advertisement|广告|ads?\b|sponsored|推广',
            r'(?i)click here|点击这里|立即购买|buy now',
            r'(?i)subscribe|订阅|newsletter|邮件列表',
            r'(?i)cookie|privacy policy|隐私政策|使用条款',
            r'(?i)follow us|关注我们|social media|社交媒体',
            r'(?i)share this|分享|like us|点赞',
            r'(?i)related articles|相关文章|recommended|推荐阅读',
            r'(?i)tags?:|标签[:：]|categories?:|分类[:：]',
            r'(?i)comments?:|评论[:：]|leave a comment|发表评论',
            r'(?i)copyright|版权|all rights reserved|保留所有权利'
        ]
        
        # 编译正则表达式以提高性能
        self.compiled_ad_patterns = [re.compile(pattern) for pattern in self.ad_patterns]
        
        # 无用的HTML标签选择器
        self.noise_selectors = [
            '//script', '//style', '//noscript', '//iframe',
            '//nav', '//header', '//footer', '//aside',
            '//*[@class="advertisement" or @class="ad" or @class="ads"]',
            '//*[@class="sidebar" or @class="widget"]',
            '//*[@class="social" or @class="share"]',
            '//*[@class="comments" or @class="comment"]',
            '//*[@class="related" or @class="recommended"]',
            '//*[@class="tags" or @class="categories"]',
            '//*[@id="advertisement" or @id="ads" or @id="sidebar"]'
        ]
        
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
            
            # 预处理：移除明显的噪声元素
            cleaned_html = self._preprocess_html(html_content)
            
            # 使用 jusText 提取正文
            paragraphs = justext.justext(
                cleaned_html,
                self.stoplist,
                length_low=50,      # 降低短段落阈值
                length_high=150,    # 降低长段落阈值
                stopwords_low=0.25, # 降低停用词低阈值
                stopwords_high=0.35, # 提高停用词高阈值
                max_link_density=0.15, # 降低最大链接密度
                max_heading_distance=150, # 降低最大标题距离
                no_headings=False   # 是否包含标题
            )
            
            # 提取被标记为正文的段落
            good_paragraphs = []
            for paragraph in paragraphs:
                if not paragraph.is_boilerplate:
                    # 清理段落文本
                    text = paragraph.text.strip()
                    if text and len(text) > 15:  # 提高最小长度阈值
                        # 检查是否为广告或噪声内容
                        if not self._is_noise_content(text):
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
    
    def _preprocess_html(self, html_content: str) -> str:
        """预处理HTML，移除明显的噪声元素"""
        try:
            doc = html.fromstring(html_content)
            
            # 移除噪声元素
            for selector in self.noise_selectors:
                for element in doc.xpath(selector):
                    if element.getparent() is not None:
                        element.getparent().remove(element)
            
            return html.tostring(doc, encoding='unicode')
        except Exception as e:
            logger.warning(f"HTML preprocessing failed: {str(e)}")
            return html_content
    
    def _is_noise_content(self, text: str) -> bool:
        """检查文本是否为噪声内容（广告、导航等）"""
        if not text or len(text.strip()) < 10:
            return True
        
        # 检查广告和噪声模式
        for pattern in self.compiled_ad_patterns:
            if pattern.search(text):
                return True
        
        # 检查是否主要由链接组成
        link_ratio = len(re.findall(r'http[s]?://\S+', text)) / max(len(text.split()), 1)
        if link_ratio > 0.3:
            return True
        
        # 检查是否主要由特殊字符组成
        special_char_ratio = len(re.findall(r'[^\w\s\u4e00-\u9fff]', text)) / max(len(text), 1)
        if special_char_ratio > 0.5:
            return True
        
        # 检查重复内容
        words = text.split()
        if len(words) > 3:
            unique_words = set(words)
            if len(unique_words) / len(words) < 0.3:  # 重复词汇过多
                return True
        
        return False
    
    def _fallback_clean(self, html_content: str) -> str:
        """备用文本清理方法
        
        当 jusText 失败时使用的简单清理方法
        """
        try:
            # 使用 lxml 解析 HTML 并提取文本
            doc = html.fromstring(html_content)
            
            # 移除噪声元素
            for selector in self.noise_selectors:
                for element in doc.xpath(selector):
                    if element.getparent() is not None:
                        element.getparent().remove(element)
            
            # 提取文本内容
            text = doc.text_content()
            
            # 清理空白字符并过滤噪声内容
            lines = []
            for line in text.split('\n'):
                line = line.strip()
                if line and len(line) > 15 and not self._is_noise_content(line):
                    lines.append(line)
            
            result = '\n'.join(lines)
            
            logger.info("Used fallback cleaning method")
            return result
            
        except Exception as e:
            logger.error(f"Fallback cleaning failed: {str(e)}")
            # 最后的备用方案：直接返回原文本（去除 HTML 标签）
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