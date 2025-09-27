from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl
import os
import logging
from typing import Optional

from db import init_db, close_db, create_tables
from crawler import crawl_page
from models import CrawlResult, CrawlError, HealthResponse

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建FastAPI应用
app = FastAPI(
    title="Scrapy Web Crawler Service",
    description="A web crawler microservice based on Scrapy and FastAPI",
    version="1.0.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_headers=["*"],
    allow_methods=["*"],
)

# 请求模型
class CrawlRequest(BaseModel):
    url: str

# 启动事件
@app.on_event("startup")
async def startup_event():
    """应用启动时初始化数据库"""
    try:
        await init_db()
        await create_tables()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.warning(f"Database initialization failed: {e}")

# 关闭事件
@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时清理资源"""
    await close_db()
    logger.info("Database connection closed")

@app.post("/crawl", response_model=CrawlResult)
async def crawl_endpoint(request: CrawlRequest):
    """爬取网页内容接口"""
    try:
        # 验证URL格式
        if not request.url.startswith(("http://", "https://")):
            raise HTTPException(
                status_code=400,
                detail="URL must start with http:// or https://"
            )
        
        # 爬取页面
        result = await crawl_page(request.url)
        
        if not result:
            raise HTTPException(
                status_code=500,
                detail="Failed to crawl page: no content found"
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Crawl error for URL {request.url}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to crawl page: {str(e)}"
        )

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查接口"""
    return HealthResponse(status="ok")

# 错误处理
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """HTTP异常处理器"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail}
    )

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=True
    )