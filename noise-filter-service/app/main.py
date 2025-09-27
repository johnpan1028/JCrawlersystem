from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from app.cleaner import TextCleaner
import logging
import os

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Noise Filter Service",
    description="使用 jusText 去除网页文本噪音的微服务",
    version="1.0.0"
)

# 初始化文本清理器
cleaner = TextCleaner()

class FilterRequest(BaseModel):
    url: str
    clean_text: str

class FilterResponse(BaseModel):
    url: str
    filtered_text: str
    tool: str

@app.get("/")
async def root():
    """健康检查接口"""
    return {"message": "Noise Filter Service is running", "status": "healthy"}

@app.post("/filter", response_model=FilterResponse)
async def filter_text(request: FilterRequest):
    """过滤文本噪音接口"""
    try:
        logger.info(f"Processing filter request for URL: {request.url}")
        
        # 使用 jusText 清理文本
        filtered_text = cleaner.clean_text(request.clean_text)
        
        response = FilterResponse(
            url=request.url,
            filtered_text=filtered_text,
            tool="jusText"
        )
        
        logger.info(f"Successfully filtered text for URL: {request.url}")
        return response
        
    except Exception as e:
        logger.error(f"Error processing request for URL {request.url}: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"文本过滤失败: {str(e)}"
        )

@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy", "service": "noise-filter-service"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)