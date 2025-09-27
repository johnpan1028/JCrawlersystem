from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .router import router
from .database import test_db_connection
import logging
import os

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Orchestrator Service",
    description="统一调度四个爬虫微服务的编排服务",
    version="1.0.0"
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含路由
app.include_router(router)

@app.on_event("startup")
async def startup_event():
    """应用启动时的事件处理"""
    logger.info("Starting Orchestrator Service...")
    
    # 测试数据库连接
    logger.info("Testing database connection...")
    if test_db_connection():
        logger.info("✅ Database connection successful")
    else:
        logger.warning("⚠️ Database connection failed - service will continue but database features may not work")
    
    logger.info("Orchestrator Service started successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时的事件处理"""
    logger.info("Shutting down Orchestrator Service...")

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)