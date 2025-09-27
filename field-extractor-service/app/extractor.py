import re
import spacy
from typing import Dict, Optional
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FieldExtractor:
    def __init__(self):
        """初始化字段提取器"""
        try:
            # 尝试加载中文模型，如果没有则使用英文模型
            try:
                self.nlp = spacy.load("zh_core_web_sm")
            except OSError:
                logger.warning("中文模型未找到，使用英文模型")
                self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("spaCy模型未找到，将仅使用正则表达式")
            self.nlp = None
        
        # 定义正则表达式模式
        self.patterns = {
            'author': [
                r'作者[：:](\s*[\u4e00-\u9fa5a-zA-Z0-9_]+)',
                r'by\s+([a-zA-Z\u4e00-\u9fa5\s]+)',
                r'发布者[：:](\s*[\u4e00-\u9fa5a-zA-Z0-9_]+)',
                r'用户[：:](\s*[\u4e00-\u9fa5a-zA-Z0-9_]+)'
            ],
            'publish_time': [
                r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
                r'(\d{4}-\d{2}-\d{2})',
                r'(\d{2}/\d{2}/\d{4})',
                r'发布时间[：:](\s*\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
                r'时间[：:](\s*\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)'
            ],
            'price': [
                r'[￥¥$](\d+(?:\.\d{2})?)',
                r'价格[：:][￥¥$]?(\d+(?:\.\d{2})?)',
                r'售价[：:][￥¥$]?(\d+(?:\.\d{2})?)',
                r'(\d+(?:\.\d{2})?)[元]',
                r'(\d+(?:\.\d{2})?)\s*yuan'
            ],
            'comment_count': [
                r'(\d+)\s*条?评论',
                r'评论[：:]?\s*(\d+)',
                r'(\d+)\s*comments?',
                r'评价[：:]?\s*(\d+)'
            ]
        }
        self.patterns['author'].extend([
            r'author[\s:]+([A-Za-z\.\s]+)'
        ])
        self.patterns['price'].extend([
            r'\$(\d+(?:\.\d{1,2})?)',
            r'(?:price|cost)[\s:]*\$?(\d+(?:\.\d{1,2})?)'
        ])
        self.patterns['comment_count'].extend([
            r'comments?[\s:]+(\d+)'
        ])

    
    def extract_with_regex(self, text: str, field: str) -> Optional[str]:
        """使用正则表达式提取字段"""
        if field not in self.patterns:
            return None
        
        for pattern in self.patterns[field]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                result = match.group(1).strip() if match.groups() else match.group(0).strip()
                # 清理结果
                if field == 'publish_time':
                    # 标准化日期格式
                    result = re.sub(r'[年月]', '-', result)
                    result = re.sub(r'[日]', '', result)
                    result = re.sub(r'/', '-', result)
                elif field == 'price':
                    # 确保价格格式正确
                    if '.' not in result:
                        result += '.00'
                return result
        
        return None
    
    def extract_with_spacy(self, text: str) -> Dict[str, Optional[str]]:
        """使用spaCy进行命名实体识别"""
        if not self.nlp:
            return {}
        
        doc = self.nlp(text)
        extracted = {}
        
        for ent in doc.ents:
            if ent.label_ == "PERSON" and 'author' not in extracted:
                extracted['author'] = ent.text
            elif ent.label_ == "DATE" and 'publish_time' not in extracted:
                extracted['publish_time'] = ent.text
            elif ent.label_ == "MONEY" and 'price' not in extracted:
                extracted['price'] = ent.text
        
        return extracted
    
    def extract_fields(self, text: str) -> Dict[str, Optional[str]]:
        """提取所有字段"""
        if not text:
            return {"author": None, "publish_time": None, "price": None, "comment_count": None}
        
        # 首先使用正则表达式提取
        extracted = {}
        for field in ['author', 'publish_time', 'price', 'comment_count']:
            extracted[field] = self.extract_with_regex(text, field)
        
        # 如果有spaCy模型，使用它来补充提取
        if self.nlp:
            spacy_results = self.extract_with_spacy(text)
            for field, value in spacy_results.items():
                if not extracted.get(field) and value:
                    extracted[field] = value
        
        # 确保所有字段都存在
        for field in ['author', 'publish_time', 'price', 'comment_count']:
            if field not in extracted:
                extracted[field] = None
        
        logger.info(f"提取结果: {extracted}")
        return extracted

# 全局实例
extractor = FieldExtractor()