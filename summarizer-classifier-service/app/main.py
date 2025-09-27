#!/usr/bin/env python3

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import logging
import os
from .nlp import SummarizerClassifier

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Summarizer Classifier Service",
    description="文本摘要和分类微服务",
    version="1.0.0"
)

# 初始化 NLP 处理器
nlp_processor = SummarizerClassifier()

class SummarizeRequest(BaseModel):
    """摘要请求模型"""
    url: str
    clean_text: str

class SummarizeResponse(BaseModel):
    """摘要响应模型"""
    summary: str
    tags: List[str]

@app.get("/")
async def root():
    """根路径健康检查"""
    return {"message": "Summarizer Classifier Service is running"}

@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy", "service": "summarizer-classifier-service"}

@app.post("/summarize", response_model=SummarizeResponse)
async def summarize_text(request: SummarizeRequest):
    """文本摘要和分类接口"""
    try:
        logger.info(f"Processing summarization request for URL: {request.url}")
        
        # 检查输入文本长度
        if not request.clean_text or len(request.clean_text.strip()) < 10:
            raise HTTPException(
                status_code=400, 
                detail="输入文本太短，至少需要10个字符"
            )
        
        # 调用 NLP 处理器进行摘要和分类
        result = nlp_processor.process_text(
            text=request.clean_text,
            url=request.url
        )
        
        logger.info(f"Successfully processed text from URL: {request.url}")
        
        return SummarizeResponse(
            summary=result["summary"],
            tags=result["tags"]
        )
        
    except Exception as e:
        logger.error(f"Error processing summarization request: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"处理摘要请求时发生错误: {str(e)}"
        )

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)