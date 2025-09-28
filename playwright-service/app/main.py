from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
import logging
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from db import db
from crawler import crawler

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 请求模型
class CrawlRequest(BaseModel):
    url: HttpUrl

# 响应模型
class CrawlResponse(BaseModel):
    url: str
    title: str
    content: str
    html: str
    source: str
    timestamp: str

class HealthResponse(BaseModel):
    status: str

# 应用生命周期管理
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化
    logger.info("启动 Playwright 微服务...")
    db_connected = False
    
    try:
        # 尝试连接数据库（可选）
        try:
            await db.connect()
            db_connected = True
            logger.info("数据库连接成功")
        except Exception as e:
            logger.warning(f"数据库连接失败，将在无数据库模式下运行: {e}")
        
        # 启动浏览器（必须成功）
        try:
            await crawler.start_browser()
            logger.info("Playwright 浏览器启动成功")
        except Exception as e:
            logger.error(f"Playwright 浏览器启动失败，服务无法正常运行: {e}")
            raise RuntimeError(f"Failed to start Playwright browser: {e}")
        
        logger.info("Playwright 微服务启动成功")
        
    except Exception as e:
        logger.error(f"服务启动失败: {e}")
        raise
    
    yield
    
    # 关闭时清理
    logger.info("关闭 Playwright 微服务...")
    try:
        await crawler.close_browser()
        if db_connected:
            await db.disconnect()
        logger.info("Playwright 微服务关闭成功")
    except Exception as e:
        logger.error(f"服务关闭时出错: {e}")

# 创建 FastAPI 应用
app = FastAPI(
    title="Playwright 爬虫微服务",
    description="基于 Playwright 的网页爬虫微服务",
    version="1.0.0",
    lifespan=lifespan
)

@app.post("/crawl", response_model=CrawlResponse)
async def crawl_page(request: CrawlRequest):
    """爬取页面内容"""
    url = str(request.url)
    
    try:
        logger.info(f"开始爬取页面: {url}")
        
        # 使用爬虫获取页面内容
        page_data = await crawler.crawl_page(url)
        
        # 存储到数据库（如果可用）
        page_id = None
        timestamp = datetime.now().isoformat() + 'Z'
        try:
            if db.pool:
                page_metadata = {
                    "title": page_data['title'],
                    "content": page_data['content']
                }
                page_id = await db.insert_raw_page(
                    url=page_data['url'],
                    title=page_data['title'],
                    content_raw=page_data.get('html', ''),
                    page_metadata=page_metadata,
                    source="playwright",
                    fetched_at=timestamp
                )
            else:
                # 无数据库模式，使用随机 ID
                import random
                page_id = random.randint(1000, 9999)
                logger.info(f"无数据库模式，生成临时 ID: {page_id}")
        except Exception as e:
            logger.warning(f"数据库操作失败: {e}")
            import random
            page_id = random.randint(1000, 9999)
        
        logger.info(f"页面爬取完成: {url}, ID: {page_id}")
        
        return CrawlResponse(
            url=page_data['url'],
            title=page_data['title'],
            content=page_data['content'],
            html=page_data.get('html', ''),
            source="playwright",
            timestamp=timestamp
        )
        
    except Exception as e:
        logger.error(f"爬取页面失败: {url}, 错误: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"爬取页面失败: {str(e)}"
        )

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查接口"""
    return HealthResponse(status="ok")

@app.get("/")
async def root():
    """根路径"""
    return {
        "service": "Playwright 爬虫微服务",
        "version": "1.0.0",
        "status": "running"
    }

if __name__ == "__main__":
    import uvicorn
    import os
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)