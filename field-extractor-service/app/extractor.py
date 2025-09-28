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
        
        # 定义正则表达式模式 - 支持中英文字段提取
        self.patterns = {
            'author': [
                # 中文模式
                r'作者[：:]\s*([\u4e00-\u9fa5a-zA-Z0-9_\s]{1,30})',
                r'发布者[：:]\s*([\u4e00-\u9fa5a-zA-Z0-9_\s]{1,30})',
                r'用户[：:]\s*([\u4e00-\u9fa5a-zA-Z0-9_\s]{1,30})',
                r'编辑[：:]\s*([\u4e00-\u9fa5a-zA-Z0-9_\s]{1,30})',
                r'记者[：:]\s*([\u4e00-\u9fa5a-zA-Z0-9_\s]{1,30})',
                r'撰稿[：:]\s*([\u4e00-\u9fa5a-zA-Z0-9_\s]{1,30})',
                # 英文模式
                r'(?:by|author|writer|posted\s+by)[\s:]+([A-Za-z][A-Za-z0-9\s\._-]{1,50})',
                r'(?:written\s+by|created\s+by)[\s:]+([A-Za-z][A-Za-z0-9\s\._-]{1,50})',
                r'(?:edited\s+by|reporter)[\s:]+([A-Za-z][A-Za-z0-9\s\._-]{1,50})',
                r'@([A-Za-z][A-Za-z0-9_-]{2,20})',  # 用户名格式
                r'(?:author|writer)[\s:]*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',  # 标准姓名格式
                r'(?:^|\n)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)(?:\s*-\s*(?:author|writer|reporter))',  # 署名格式
            ],
            'publish_time': [
                # 中文日期格式
                r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
                r'发布时间[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
                r'时间[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
                r'更新时间[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
                r'创建时间[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
                r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{1,2}[：:]\d{1,2})',  # 带时分
                # 英文日期格式
                r'(\d{4}-\d{2}-\d{2})',
                r'(\d{2}/\d{2}/\d{4})',
                r'(\d{1,2}/\d{1,2}/\d{4})',
                r'(?:published|posted|created|updated)\s+(?:on\s+)?(\d{4}-\d{2}-\d{2})',
                r'(?:published|posted|created|updated)\s+(?:on\s+)?(\d{1,2}/\d{1,2}/\d{4})',
                r'(?:date|time)[\s:]+([A-Za-z]+\s+\d{1,2},?\s+\d{4})',  # "January 15, 2024"
                r'(\d{1,2}\s+[A-Za-z]+\s+\d{4})',  # "15 January 2024"
                r'([A-Za-z]+\s+\d{1,2},?\s+\d{4})',  # "January 15, 2024"
                r'(\d{4}-\d{2}-\d{2}\s+\d{1,2}:\d{1,2})',  # "2024-01-15 14:30"
                r'(\d{1,2}/\d{1,2}/\d{4}\s+\d{1,2}:\d{1,2})',  # "1/15/2024 14:30"
            ],
            'price': [
                # 中文价格格式
                r'[￥¥]([\d,]+(?:\.\d{1,2})?)',
                r'价格[：:][￥¥$]?\s*([\d,]+(?:\.\d{1,2})?)',
                r'售价[：:][￥¥$]?\s*([\d,]+(?:\.\d{1,2})?)',
                r'原价[：:][￥¥$]?\s*([\d,]+(?:\.\d{1,2})?)',
                r'现价[：:][￥¥$]?\s*([\d,]+(?:\.\d{1,2})?)',
                r'([\d,]+(?:\.\d{1,2})?)[元]',
                r'([\d,]+(?:\.\d{1,2})?)\s*yuan',
                r'([\d,]+(?:\.\d{1,2})?)\s*人民币',
                # 英文价格格式
                r'\$([\d,]+(?:\.\d{1,2})?)',
                r'(?:price|cost|amount|value)[\s:]*\$?\s*([\d,]+(?:\.\d{1,2})?)',
                r'(?:USD|usd)\s*\$?\s*([\d,]+(?:\.\d{1,2})?)',
                r'([\d,]+(?:\.\d{1,2})?)\s*(?:USD|usd|dollars?)',
                r'€([\d,]+(?:\.\d{1,2})?)',  # 欧元
                r'£([\d,]+(?:\.\d{1,2})?)',  # 英镑
                r'([\d,]+(?:\.\d{1,2})?)\s*(?:EUR|eur|euros?)',
                r'([\d,]+(?:\.\d{1,2})?)\s*(?:GBP|gbp|pounds?)',
                r'(?:starting\s+at|from)\s*\$?([\d,]+(?:\.\d{1,2})?)',
                r'(?:only|just)\s*\$?([\d,]+(?:\.\d{1,2})?)',
            ],
            'comment_count': [
                # 中文评论数格式
                r'([\d,]+)\s*条?评论',
                r'评论[：:]\s*([\d,]+)',
                r'回复[：:]\s*([\d,]+)',
                r'([\d,]+)\s*条?回复',
                r'([\d,]+)\s*人评论',
                r'([\d,]+)\s*条?留言',
                r'留言[：:]\s*([\d,]+)',
                r'([\d,]+)\s*条?点评',
                r'点评[：:]\s*([\d,]+)',
                # 英文评论数格式
                r'([\d,]+)\s*comments?',
                r'([\d,]+)\s*replies?',
                r'([\d,]+)\s*reviews?',
                r'([\d,]+)\s*ratings?',
                r'comments?[\s:]+\(([\d,]+)\)',
                r'replies?[\s:]+\(([\d,]+)\)',
                r'reviews?[\s:]+\(([\d,]+)\)',
                r'ratings?[\s:]+\(([\d,]+)\)',
                r'([\d,]+)\s*(?:user|customer)\s*(?:comments?|reviews?|ratings?)',
                r'([\d,]+)\s*(?:people|users?)\s*(?:commented|reviewed|rated)',
            ]
        }

    
    def extract_with_regex(self, text: str, field: str) -> Optional[str]:
        """使用正则表达式提取字段 - 支持中英文内容"""
        if field not in self.patterns:
            return None
        
        for pattern in self.patterns[field]:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                result = match.group(1).strip() if match.groups() else match.group(0).strip()
                
                # 字段特定的清理和标准化
                if field == 'author':
                    # 清理作者名称
                    result = re.sub(r'^[@]', '', result)  # 移除开头的@
                    result = re.sub(r'\s+', ' ', result)  # 标准化空格
                    if len(result) > 50:  # 限制长度
                        result = result[:50]
                elif field == 'publish_time':
                    # 标准化日期格式
                    result = re.sub(r'[年月]', '-', result)
                    result = re.sub(r'[日]', '', result)
                    result = re.sub(r'/', '-', result)
                    # 处理英文月份名称
                    month_map = {
                        'january': '01', 'february': '02', 'march': '03', 'april': '04',
                        'may': '05', 'june': '06', 'july': '07', 'august': '08',
                        'september': '09', 'october': '10', 'november': '11', 'december': '12',
                        'jan': '01', 'feb': '02', 'mar': '03', 'apr': '04',
                        'jun': '06', 'jul': '07', 'aug': '08', 'sep': '09',
                        'oct': '10', 'nov': '11', 'dec': '12'
                    }
                    for month_name, month_num in month_map.items():
                        result = re.sub(rf'\b{month_name}\b', month_num, result, flags=re.IGNORECASE)
                elif field == 'price':
                    # 清理价格格式
                    result = re.sub(r'[,]', '', result)  # 移除千位分隔符
                    if '.' not in result and result.isdigit():
                        result += '.00'
                elif field == 'comment_count':
                    # 清理评论数格式
                    result = re.sub(r'[,]', '', result)  # 移除千位分隔符
                    if not result.isdigit():
                        continue  # 跳过非数字结果
                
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
        """提取所有字段 - 支持中英文内容"""
        if not text:
            return {"author": None, "publish_time": None, "price": None, "comment_count": None}
        
        # 预处理文本：清理HTML实体和多余空格
        cleaned_text = re.sub(r'&[a-zA-Z]+;', ' ', text)  # 移除HTML实体
        cleaned_text = re.sub(r'\s+', ' ', cleaned_text)  # 标准化空格
        
        # 首先使用正则表达式提取
        extracted = {}
        for field in ['author', 'publish_time', 'price', 'comment_count']:
            extracted[field] = self.extract_with_regex(cleaned_text, field)
        
        # 如果有spaCy模型，使用它来补充提取
        if self.nlp:
            try:
                spacy_results = self.extract_with_spacy(cleaned_text)
                for field, value in spacy_results.items():
                    if not extracted.get(field) and value:
                        extracted[field] = value
            except Exception as e:
                logger.warning(f"spaCy提取失败: {e}")
        
        # 确保所有字段都存在
        for field in ['author', 'publish_time', 'price', 'comment_count']:
            if field not in extracted:
                extracted[field] = None
        
        # 验证提取结果的合理性
        if extracted.get('comment_count'):
            try:
                count = int(extracted['comment_count'])
                if count < 0 or count > 1000000:  # 合理范围检查
                    extracted['comment_count'] = None
            except ValueError:
                extracted['comment_count'] = None
        
        logger.info(f"字段提取结果: {extracted}")
        return extracted

# 全局实例
extractor = FieldExtractor()