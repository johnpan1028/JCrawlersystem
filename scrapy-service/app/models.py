from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class CrawlResult(BaseModel):
    """爬取结果模型"""
    url: str
    title: str
    content: str
    html: Optional[str] = None
    source: str
    timestamp: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() + 'Z'
        }

class CrawlError(BaseModel):
    """爬取错误模型"""
    error: str

class HealthResponse(BaseModel):
    """健康检查响应模型"""
    status: str

class Page(BaseModel):
    """页面数据模型"""
    id: Optional[int] = None
    url: str
    title: str
    content: str
    html: Optional[str] = None
    source: str
    timestamp: datetime
    created_at: Optional[datetime] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() + 'Z'
        }