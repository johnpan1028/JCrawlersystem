from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CleanRequest(BaseModel):
    """内容提取请求模型"""
    url: str = Field(..., description="目标网页 URL")
    raw_html: str = Field(..., description="原始 HTML 内容")

    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com/article",
                "raw_html": "<html><head><title>示例文章</title></head><body><p>这是文章内容...</p></body></html>"
            }
        }


class CleanResponse(BaseModel):
    """内容提取响应模型"""
    url: str = Field(..., description="原始 URL")
    title: str = Field(..., description="提取的标题")
    clean_text: str = Field(..., description="提取的正文")
    image: Optional[str] = Field(None, description="主要图片 URL")
    tool: str = Field(..., description="使用的提取工具")

    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com/article",
                "title": "示例文章",
                "clean_text": "这是文章内容...",
                "image": "https://example.com/image.jpg",
                "tool": "newspaper3k"
            }
        }


class HealthResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(..., description="服务状态")
    timestamp: str = Field(..., description="检查时间")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-15T10:30:00Z"
            }
        }


class ErrorResponse(BaseModel):
    """错误响应模型"""
    error: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误信息")
    status_code: int = Field(..., description="HTTP 状态码")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "Invalid input parameters",
                "status_code": 400
            }
        }