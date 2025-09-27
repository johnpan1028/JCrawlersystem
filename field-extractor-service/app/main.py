from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Optional
import logging
import os
from .extractor import extractor

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建FastAPI应用
app = FastAPI(
    title="Field Extractor Service",
    description="从清理后的文本中提取结构化字段的微服务",
    version="1.0.0"
)

# 请求模型
class ExtractRequest(BaseModel):
    url: str
    clean_text: str

# 响应模型
class ExtractResponse(BaseModel):
    fields: Dict[str, Optional[str]]

@app.get("/")
async def root():
    """根路径，返回服务信息"""
    return {
        "service": "field-extractor-service",
        "version": "1.0.0",
        "description": "从清理后的文本中提取结构化字段",
        "endpoints": {
            "/extract": "POST - 提取字段",
            "/health": "GET - 健康检查"
        }
    }

@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy", "service": "field-extractor-service"}

@app.post("/extract", response_model=ExtractResponse)
async def extract_fields(request: ExtractRequest):
    """提取字段接口"""
    try:
        logger.info(f"收到提取请求，URL: {request.url}")
        
        # 验证输入
        if not request.clean_text or not request.clean_text.strip():
            raise HTTPException(status_code=400, detail="clean_text 不能为空")
        
        # 提取字段
        fields = extractor.extract_fields(request.clean_text)
        
        logger.info(f"字段提取完成: {fields}")
        
        return ExtractResponse(fields=fields)
    
    except Exception as e:
        logger.error(f"字段提取失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"字段提取失败: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)