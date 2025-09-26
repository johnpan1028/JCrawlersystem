# Colly网页爬虫微服务技术架构文档

## 1. 架构设计

```mermaid
graph TD
    A[客户端] --> B[Gin Web框架]
    B --> C[Colly爬虫引擎]
    B --> D[数据库层]
    C --> E[目标网站]
    D --> F[PostgreSQL数据库]
    
    subgraph "应用层"
        B
        C
    end
    
    subgraph "数据层"
        F
    end
    
    subgraph "外部服务"
        E
    end
```

## 2. 技术描述

- 后端：Go 1.22+ + Gin框架 + Colly爬虫框架
- 数据库：PostgreSQL 15
- 容器化：Docker + Docker Compose
- 依赖管理：Go Modules

## 3. 路由定义

| 路由 | 用途 |
|------|------|
| POST /crawl | 爬虫接口，接收URL参数并返回抓取结果 |
| GET /health | 健康检查接口，返回服务状态 |

## 4. API定义

### 4.1 核心API

**网页爬虫接口**
```
POST /crawl
```

请求参数：
| 参数名称 | 参数类型 | 是否必需 | 描述 |
|----------|----------|----------|------|
| url | string | true | 要爬取的目标网页URL |

响应参数：
| 参数名称 | 参数类型 | 描述 |
|----------|----------|------|
| url | string | 爬取的URL地址 |
| title | string | 网页标题（从title标签提取） |
| content | string | 网页内容（从所有p标签提取并拼接） |
| source | string | 数据来源标识，固定为"colly" |
| timestamp | string | 爬取时间戳，ISO 8601格式 |

成功响应示例：
```json
{
  "url": "https://example.com",
  "title": "Example Domain",
  "content": "This domain is for use in illustrative examples in documents.",
  "source": "colly",
  "timestamp": "2025-01-09T12:34:56Z"
}
```

错误响应示例：
```json
{
  "error": "Request failed with status 403"
}
```

**健康检查接口**
```
GET /health
```

响应参数：
| 参数名称 | 参数类型 | 描述 |
|----------|----------|------|
| status | string | 服务状态，固定返回"ok" |

响应示例：
```json
{
  "status": "ok"
}
```

## 5. 服务架构图

```mermaid
graph TD
    A[HTTP请求] --> B[Gin路由层]
    B --> C[控制器层]
    C --> D[爬虫服务层]
    C --> E[数据库服务层]
    D --> F[Colly爬虫引擎]
    E --> G[PostgreSQL连接池]
    
    subgraph 服务端
        B
        C
        D
        E
        F
        G
    end
```

## 6. 数据模型

### 6.1 数据模型定义

```mermaid
erDiagram
    PAGES {
        int id PK
        text url
        text title
        text content
        text source
        timestamptz timestamp
    }
```

### 6.2 数据定义语言

**页面数据表 (pages)**
```sql
-- 创建表
CREATE TABLE IF NOT EXISTS pages (
    id SERIAL PRIMARY KEY,
    url TEXT NOT NULL,
    title TEXT,
    content TEXT,
    source TEXT NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_pages_url ON pages(url);
CREATE INDEX IF NOT EXISTS idx_pages_timestamp ON pages(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_pages_source ON pages(source);

-- 示例数据
INSERT INTO pages (url, title, content, source) VALUES 
('https://example.com', 'Example Domain', 'This domain is for use in illustrative examples.', 'colly');
```

**环境变量配置**
- `DATABASE_URL`: PostgreSQL连接字符串，格式为 `postgres://admin:secret@postgres:5432/crawler_db`
- `PORT`: 服务监听端口，默认8000
- `GIN_MODE`: Gin框架运行模式，生产环境设置为release

**Docker配置**
- 服务端口：8000
- 数据库：PostgreSQL 15
- 数据库用户：admin
- 数据库密码：secret
- 数据库名称：crawler_db