你是一个资深 Node.js/TypeScript 开发工程师，请为我开发一个基于 Crawlee 的网页爬虫微服务。

## 技术要求
1. 使用 Node.js 20+ 和 TypeScript
2. 使用 Crawlee 官方库
3. 使用 Express 作为 Web API 框架
4. 使用 PostgreSQL 存储结果 (pg 库)
5. 使用 ts-node / npm scripts 管理

## 功能需求
- 提供 HTTP API：
  - POST /crawl
    请求参数：{ "url": "https://example.com" }
    执行流程：
      a. 使用 Crawlee 的 PlaywrightCrawler 抓取网页
      b. 提取 <title> 标签作为标题
      c. 提取 <p> 标签文本拼接为 content
      d. 存储到 PostgreSQL 表 pages
      e. 返回 JSON 响应
  - GET /health
    返回 {"status":"ok"}

- 响应格式统一，与 Colly/Scrapy 微服务一致。

## 数据库
同 Colly 微服务，统一 PostgreSQL。

## 项目结构
crawlee-service/
  ├── src/
  │   ├── index.ts
  │   ├── crawler.ts
  │   ├── db.ts
  ├── package.json
  ├── tsconfig.json
  ├── Dockerfile
  ├── docker-compose.yaml
  └── README.md

## Docker 要求
- 提供 Dockerfile 构建服务。
- 提供 docker-compose.yaml，包含：
  - crawlee-service
  - postgres 服务 (postgres:15, admin/secret, crawler_db)
- crawlee-service 使用 DATABASE_URL 环境变量。

## 测试要求
- curl POST /crawl 返回 JSON 示例
- curl GET /health 返回 {"status":"ok"}
