# Content Extractor Service 技术架构文档

## 1. Architecture design

```mermaid
graph TD
  A[客户端请求] --> B[FastAPI 应用]
  B --> C[内容提取服务层]
  C --> D[Newspaper3k 库]
  C --> E[Readability 库 (备选)]
  B --> F[响应处理]

  subgraph "应用层"
    B
    F
  end

  subgraph "业务逻辑层"
    C
  end

  subgraph "第三方库"
    D
    E
  end
```

## 2. Technology Description

- Frontend: 无前端界面，仅提供 API 服务
- Backend: FastAPI@0.104.1 + uvicorn@0.24.0 + newspaper3k@0.2.8
- 容器化: Docker + Python 3.11

## 3. Route definitions

| Route | Purpose |
|-------|----------|
| POST /clean | 主要内容提取接口，接收 URL 和 HTML，返回提取的结构化内容 |
| GET /health | 健康检查接口，返回服务状态 |
| GET /docs | FastAPI 自动生成的 Swagger UI 文档 |
| GET /redoc | FastAPI 自动生成的 ReDoc 文档 |

## 4. API definitions

### 4.1 Core API

内容提取接口
```
POST /clean
```

Request:
| Param Name | Param Type | isRequired | Description |
|------------|------------|------------|-------------|
| url | string | true | 目标网页的 URL 地址 |
| raw_html | string | true | 原始 HTML 内容 |

Response:
| Param Name | Param Type | Description |
|------------|------------|-------------|
| url | string | 原始 URL 地址 |
| title | string | 提取的网页标题 |
| clean_text | string | 提取的正文内容 |
| image | string | 主要图片 URL |
| tool | string | 使用的提取工具名称 |

Example Request:
```json
{
  "url": "https://example.com/article",
  "raw_html": "<html><head><title>示例文章</title></head><body><p>这是文章内容...</p></body></html>"
}
```

Example Response:
```json
{
  "url": "https://example.com/article",
  "title": "示例文章",
  "clean_text": "这是文章内容...",
  "image": "https://example.com/image.jpg",
  "tool": "newspaper3k"
}
```

健康检查接口
```
GET /health
```

Response:
| Param Name | Param Type | Description |
|------------|------------|-------------|
| status | string | 服务状态 |
| timestamp | string | 检查时间戳 |

Example Response:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## 5. Server architecture diagram

```mermaid
graph TD
  A[FastAPI 应用] --> B[路由层]
  B --> C[业务逻辑层]
  C --> D[内容提取服务]
  D --> E[Newspaper3k 处理器]
  D --> F[Readability 处理器]
  C --> G[响应格式化]
  G --> H[JSON 响应]

  subgraph "FastAPI 框架"
    A
    B
    G
    H
  end

  subgraph "业务层"
    C
    D
  end

  subgraph "处理器层"
    E
    F
  end
```

## 6. Data model

### 6.1 Data model definition

本服务为无状态 API 服务，不需要持久化数据存储。所有数据模型均为请求/响应的数据传输对象 (DTO)。

```mermaid
classDiagram
  class CleanRequest {
    +string url
    +string raw_html
  }
  
  class CleanResponse {
    +string url
    +string title
    +string clean_text
    +string image
    +string tool
  }
  
  class HealthResponse {
    +string status
    +string timestamp
  }
  
  class ErrorResponse {
    +string error
    +string message
    +int status_code
  }
```

### 6.2 Data Definition Language

本服务不使用数据库，所有数据结构通过 Pydantic 模型定义：

```python
# 请求模型
class CleanRequest(BaseModel):
    url: str = Field(..., description="目标网页 URL")
    raw_html: str = Field(..., description="原始 HTML 内容")

# 响应模型
class CleanResponse(BaseModel):
    url: str = Field(..., description="原始 URL")
    title: str = Field(..., description="提取的标题")
    clean_text: str = Field(..., description="提取的正文")
    image: Optional[str] = Field(None, description="主要图片 URL")
    tool: str = Field(..., description="使用的提取工具")

# 健康检查响应
class HealthResponse(BaseModel):
    status: str = Field(..., description="服务状态")
    timestamp: str = Field(..., description="检查时间")

# 错误响应
class ErrorResponse(BaseModel):
    error: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误信息")
    status_code: int = Field(..., description="HTTP 状态码")
```