from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional
import logging
import os
from contextlib import asynccontextmanager

from .dedup import get_dedup_service
from .database import close_database

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 请求模型
class DedupRequest(BaseModel):
    url: str = Field(..., description="内容的URL地址", max_length=2048)
    clean_text: str = Field(..., description="清理后的正文内容", min_length=1)
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com/article/123",
                "clean_text": "这是一篇关于人工智能的文章内容..."
            }
        }

# 响应模型
class DedupResponse(BaseModel):
    is_duplicate: bool = Field(..., description="是否为重复内容")
    similarity_score: float = Field(..., description="相似度分数 (0.0-1.0)", ge=0.0, le=1.0)
    existing_id: Optional[int] = Field(None, description="已存在内容的ID（如果是重复内容）")
    existing_url: Optional[str] = Field(None, description="已存在内容的URL（如果是重复内容）")
    new_id: Optional[int] = Field(None, description="新内容的ID（如果不是重复内容）")
    hamming_distance: Optional[int] = Field(None, description="汉明距离（如果是重复内容）")
    
    class Config:
        json_schema_extra = {
            "example": {
                "is_duplicate": True,
                "similarity_score": 0.92,
                "existing_id": 123,
                "existing_url": "https://example.com/article/456",
                "new_id": None,
                "hamming_distance": 2
            }
        }

# 健康检查响应模型
class HealthResponse(BaseModel):
    status: str = Field(..., description="服务状态")
    service: str = Field(..., description="服务名称")
    version: str = Field(..., description="服务版本")
    database_connected: bool = Field(..., description="数据库连接状态")

# 应用生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时的初始化
    logger.info("Starting dedup-service...")
    
    # 检查必要的环境变量
    if not os.getenv('DATABASE_URL'):
        logger.warning("DATABASE_URL environment variable is not set - service will run in limited mode")
    else:
        # 尝试初始化去重服务（这会同时初始化数据库连接）
        try:
            dedup_service = get_dedup_service()
            logger.info("Dedup service initialized successfully")
        except Exception as e:
            logger.warning(f"Failed to initialize dedup service: {e} - service will run in limited mode")
    
    yield
    
    # 关闭时的清理
    logger.info("Shutting down dedup-service...")
    try:
        close_database()
        logger.info("Database connection closed")
    except Exception as e:
        logger.warning(f"Error closing database: {e}")

# 创建 FastAPI 应用
app = FastAPI(
    title="Dedup Service",
    description="基于 SimHash 算法的内容去重微服务",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

@app.get("/", response_model=dict)
async def root():
    """根路径，返回服务基本信息"""
    return {
        "service": "dedup-service",
        "version": "1.0.0",
        "description": "基于 SimHash 算法的内容去重微服务",
        "endpoints": {
            "dedup": "/dedup",
            "health": "/health",
            "docs": "/docs"
        }
    }

@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "ok"}

@app.post("/dedup", response_model=DedupResponse)
async def check_duplicate(request: DedupRequest):
    """
    检查内容是否重复
    
    Args:
        request: 包含URL和清理后文本的请求
        
    Returns:
        去重检查结果
        
    Raises:
        HTTPException: 当处理过程中发生错误时
    """
    try:
        logger.info(f"Processing dedup request for URL: {request.url}")
        
        # 获取去重服务实例
        dedup_service = get_dedup_service()
        
        # 执行去重检查
        result = dedup_service.check_duplicate(request.url, request.clean_text)
        
        # 构建响应
        response = DedupResponse(
            is_duplicate=result["is_duplicate"],
            similarity_score=result["similarity_score"],
            existing_id=result.get("existing_id"),
            existing_url=result.get("existing_url"),
            new_id=result.get("new_id"),
            hamming_distance=result.get("hamming_distance")
        )
        
        logger.info(
            f"Dedup check completed: duplicate={result['is_duplicate']}, "
            f"similarity={result['similarity_score']:.4f}"
        )
        
        return response
        
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid input: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Internal error during dedup check: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error occurred during duplicate check"
        )

@app.get("/content/{content_id}", response_model=dict)
async def get_content(content_id: int):
    """
    根据ID获取内容信息
    
    Args:
        content_id: 内容ID
        
    Returns:
        内容信息
        
    Raises:
        HTTPException: 当内容不存在或发生错误时
    """
    try:
        dedup_service = get_dedup_service()
        content = dedup_service.get_content_info(content_id)
        
        if not content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Content with ID {content_id} not found"
            )
        
        return {
            "id": content["id"],
            "url": content["url"],
            "simhash_value": content["simhash_value"],
            "created_at": content["created_at"].isoformat() if content["created_at"] else None,
            "text_length": len(content["clean_text"]),
            "text_preview": content["clean_text"][:200] + "..." if len(content["clean_text"]) > 200 else content["clean_text"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting content {content_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error occurred while retrieving content"
        )

if __name__ == "__main__":
    import uvicorn
    
    # 从环境变量获取配置
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    
    logger.info(f"Starting server on {host}:{port}")
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=False,
        log_level="info"
    )