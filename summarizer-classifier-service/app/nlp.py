#!/usr/bin/env python3

import logging
import re
from typing import Dict, List
from transformers import pipeline, AutoTokenizer, AutoModelForSeq2SeqLM
import torch

logger = logging.getLogger(__name__)

class SummarizerClassifier:
    """文本摘要和分类处理器"""
    
    def __init__(self):
        """初始化模型和分类器"""
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Using device: {self.device}")
        
        # 初始化摘要模型 (使用轻量级的 T5 模型)
        try:
            self.summarizer = pipeline(
                "summarization",
                model="t5-small",
                device=0 if self.device == "cuda" else -1,
                max_length=150,
                min_length=30,
                do_sample=False
            )
            logger.info("Summarization model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load summarization model: {e}")
            self.summarizer = None
        
        # 预定义的分类标签和关键词
        self.classification_keywords = {
            "科技": ["AI", "人工智能", "机器学习", "深度学习", "算法", "技术", "科技", "创新", "数字化", "互联网", "软件", "硬件", "编程", "开发"],
            "新闻": ["新闻", "报道", "消息", "事件", "发生", "宣布", "发布", "最新", "今日", "昨日", "本周", "本月"],
            "商业": ["商业", "企业", "公司", "市场", "经济", "投资", "融资", "股票", "财经", "金融", "业务", "营收", "利润"],
            "教育": ["教育", "学习", "培训", "课程", "学校", "大学", "研究", "学术", "知识", "技能", "教学"],
            "健康": ["健康", "医疗", "医学", "疾病", "治疗", "药物", "医院", "医生", "保健", "养生", "运动", "营养"],
            "娱乐": ["娱乐", "电影", "音乐", "游戏", "明星", "演员", "导演", "综艺", "电视剧", "动漫", "体育"],
            "生活": ["生活", "日常", "家庭", "美食", "旅游", "购物", "时尚", "文化", "艺术", "社会", "环境"]
        }
    
    def process_text(self, text: str, url: str = "") -> Dict[str, any]:
        """处理文本，生成摘要和标签"""
        try:
            # 预处理文本
            cleaned_text = self._preprocess_text(text)
            
            # 生成摘要
            summary = self._generate_summary(cleaned_text)
            
            # 生成分类标签
            tags = self._classify_text(cleaned_text, url)
            
            return {
                "summary": summary,
                "tags": tags
            }
            
        except Exception as e:
            logger.error(f"Error processing text: {e}")
            # 返回默认结果
            return {
                "summary": self._generate_fallback_summary(text),
                "tags": ["其他"]
            }
    
    def _preprocess_text(self, text: str) -> str:
        """预处理文本"""
        # 移除多余的空白字符
        text = re.sub(r'\s+', ' ', text.strip())
        
        # 限制文本长度（T5模型有输入长度限制）
        max_length = 512
        if len(text) > max_length:
            text = text[:max_length]
        
        return text
    
    def _generate_summary(self, text: str) -> str:
        """生成文本摘要"""
        try:
            if self.summarizer is None:
                return self._generate_fallback_summary(text)
            
            # 使用 T5 模型生成摘要
            result = self.summarizer(text, max_length=150, min_length=30, do_sample=False)
            summary = result[0]['summary_text']
            
            # 确保摘要不为空
            if not summary or len(summary.strip()) < 10:
                return self._generate_fallback_summary(text)
            
            return summary.strip()
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return self._generate_fallback_summary(text)
    
    def _generate_fallback_summary(self, text: str) -> str:
        """生成备用摘要（简单截取前几句）"""
        sentences = re.split(r'[。！？.!?]', text)
        # 取前2-3句作为摘要
        summary_sentences = []
        total_length = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and total_length + len(sentence) < 200:
                summary_sentences.append(sentence)
                total_length += len(sentence)
                if len(summary_sentences) >= 3:
                    break
        
        if summary_sentences:
            return '。'.join(summary_sentences) + '。'
        else:
            # 如果没有找到句子，直接截取前150个字符
            return text[:150] + '...' if len(text) > 150 else text
    
    def _classify_text(self, text: str, url: str = "") -> List[str]:
        """基于关键词的文本分类"""
        tags = set()
        text_lower = text.lower()
        url_lower = url.lower() if url else ""
        
        # 合并文本和URL进行分析
        combined_text = f"{text_lower} {url_lower}"
        
        # 基于关键词匹配进行分类
        for category, keywords in self.classification_keywords.items():
            for keyword in keywords:
                if keyword.lower() in combined_text:
                    tags.add(category)
                    break  # 找到一个关键词就足够了
        
        # 如果没有匹配到任何标签，添加默认标签
        if not tags:
            tags.add("其他")
        
        # 限制标签数量
        return list(tags)[:5]
    
    def get_model_info(self) -> Dict[str, str]:
        """获取模型信息"""
        return {
            "summarization_model": "t5-small",
            "classification_method": "keyword-based",
            "device": self.device,
            "status": "ready" if self.summarizer else "fallback_mode"
        }