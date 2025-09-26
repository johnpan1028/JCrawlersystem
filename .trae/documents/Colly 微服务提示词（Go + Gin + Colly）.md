你是一个资深 Go 开发工程师，请为我开发一个基于 Colly 的网页爬虫微服务。

## 技术要求
1. 使用 Go 1.22+
2. 使用官方 Colly 框架 (github.com/gocolly/colly)
3. 使用 Gin 作为 Web API 框架
4. 使用 PostgreSQL 存储抓取结果
5. 使用 go modules 管理依赖

## 功能需求
- 提供 HTTP API：
  - POST /crawl  
    请求参数：{ "url": "https://example.com" }  
    执行流程：
      a. 使用 Colly 抓取页面  
      b. 提取 <title> 标签作为标题  
      c. 提取 <p> 标签的纯文本拼接为 content  
      d. 存储到 PostgreSQL 表 pages  
      e. 返回 JSON 响应  
  - GET /health  
    返回 {"status":"ok"}

- API 响应格式统一：
  成功：
  {
    "url": "...",
    "title": "...",
    "content": "...",
    "source": "colly",
    "timestamp": "2025-09-25T12:34:56Z"
  }

  失败：
  { "error": "Request failed with status 403" }

## 数据库
- 使用 PostgreSQL
- 表结构：
  CREATE TABLE IF NOT EXISTS pages (
      id SERIAL PRIMARY KEY,
      url TEXT NOT NULL,
      title TEXT,
      content TEXT,
      source TEXT NOT NULL,
      timestamp TIMESTAMPTZ DEFAULT NOW()
  );

## 项目结构
colly-service/
  ├── main.go
  ├── crawler.go
  ├── db.go
  ├── go.mod
  ├── go.sum
  ├── Dockerfile
  ├── docker-compose.yaml
  └── README.md

## Docker 要求
- 提供 Dockerfile，能构建服务：  
    docker build -t colly-service .  
    docker run -p 8000:8000 colly-service
- 提供 docker-compose.yaml，同时包含：
  - colly-service
  - postgres 服务 (使用 postgres:15 镜像，用户 admin，密码 secret，数据库 crawler_db)
- colly-service 使用环境变量 DATABASE_URL 连接数据库：  
  postgres://admin:secret@postgres:5432/crawler_db
- 在 docker-compose 中配置 colly-service depends_on postgres

## 测试要求
- curl POST /crawl 返回 JSON 示例
- curl GET /health 返回 {"status":"ok"}
