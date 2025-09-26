你是一个资深 Python 开发工程师，请为我开发一个基于 Playwright 的网页爬虫微服务。

## 技术要求
1. 使用 Python 3.11+
2. 使用 Playwright 官方库
3. 使用 FastAPI 作为 Web API 框架
4. 使用 PostgreSQL 存储抓取结果
5. 使用 requirements.txt 管理依赖

## 功能需求
- 提供 HTTP API：
  - POST /crawl
    请求参数：{ "url": "https://example.com" }
    执行流程：
      a. 启动 headless Chromium
      b. 打开目标 URL 并等待渲染完成
      c. 提取 <title> 标签作为标题
      d. 提取 <p> 标签文本拼接为 content
      e. 存储到 PostgreSQL 表 pages
      f. 返回 JSON 响应
  - GET /health
    返回 {"status":"ok"}

- 响应格式统一，与 Colly/Scrapy/Crawlee 微服务一致。

## 数据库
同 Colly 微服务，统一 PostgreSQL。

## 项目结构
playwright-service/
  ├── app/
  │   ├── main.py
  │   ├── crawler.py
  │   ├── db.py
  ├── requirements.txt
  ├── Dockerfile
  ├── docker-compose.yaml
  └── README.md

## Docker 要求
- 提供 Dockerfile 构建服务。
- 提供 docker-compose.yaml，包含：
  - playwright-service
  - postgres 服务 (postgres:15, admin/secret, crawler_db)
- playwright-service 使用 DATABASE_URL 环境变量。
- 确保 Dockerfile 内安装 Playwright 浏览器依赖。

## 测试要求
- curl POST /crawl 返回 JSON 示例
- curl GET /health 返回 {"status":"ok"}
