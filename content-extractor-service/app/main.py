from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import os
import time
from datetime import datetime
from .models import CleanRequest, CleanResponse, HealthResponse, ErrorResponse
from .extractor import extractor

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建 FastAPI 应用实例
app = FastAPI(
    title="Content Extractor Service",
    description="基于 Newspaper3k 的网页内容提取微服务",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    # 记录请求信息
    logger.info(f"收到请求: {request.method} {request.url}")
    
    # 处理请求
    response = await call_next(request)
    
    # 计算处理时间
    process_time = time.time() - start_time
    
    # 记录响应信息
    logger.info(
        f"请求处理完成: {request.method} {request.url} - "
        f"状态码: {response.status_code} - 耗时: {process_time:.3f}s"
    )
    
    return response


# 全局异常处理器
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"未处理的异常: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="InternalServerError",
            message="服务内部错误，请稍后重试",
            status_code=500
        ).dict()
    )


# HTTP 异常处理器
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(f"HTTP 异常: {exc.status_code} - {exc.detail}")
    
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error="HTTPException",
            message=exc.detail,
            status_code=exc.status_code
        ).dict()
    )


@app.get("/health", response_model=HealthResponse, tags=["健康检查"])
async def health_check():
    """
    健康检查接口
    
    Returns:
        HealthResponse: 服务健康状态
    """
    logger.info("执行健康检查")
    
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat() + "Z"
    )


@app.post("/clean", response_model=CleanResponse, tags=["内容提取"])
async def clean_content(request: CleanRequest):
    """
    内容提取接口
    
    从提供的 HTML 内容中提取结构化信息，包括标题、正文和主图。
    
    Args:
        request: 包含 URL 和 HTML 内容的请求对象
        
    Returns:
        CleanResponse: 提取的结构化内容
        
    Raises:
        HTTPException: 当输入参数无效或提取失败时
    """
    try:
        # 验证输入参数
        if not request.url or not request.url.strip():
            raise HTTPException(
                status_code=400,
                detail="URL 不能为空"
            )
        
        if not request.raw_html or not request.raw_html.strip():
            raise HTTPException(
                status_code=400,
                detail="HTML 内容不能为空"
            )
        
        logger.info(f"开始处理内容提取请求: {request.url}")
        
        # 执行内容提取
        result = extractor.extract_content(request)
        
        logger.info(f"内容提取成功: {request.url}")
        
        return result
        
    except HTTPException:
        # 重新抛出 HTTP 异常
        raise
    except Exception as e:
        logger.error(f"内容提取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"内容提取失败: {str(e)}"
        )


@app.get("/", tags=["根路径"])
async def root():
    """
    根路径接口
    
    Returns:
        dict: 服务基本信息
    """
    return {
        "service": "Content Extractor Service",
        "version": "1.0.0",
        "description": "基于 Newspaper3k 的网页内容提取微服务",
        "endpoints": {
            "health": "/health",
            "clean": "/clean",
            "docs": "/docs",
            "redoc": "/redoc"
        }
    }


if __name__ == "__main__":
    import uvicorn
    import os

    logger.info("Starting Content Extractor Service")

    port = int(os.getenv("PORT", 8000))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=False,
        log_level="info"
    )
