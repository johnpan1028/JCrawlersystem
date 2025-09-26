你是一个资深 Python 开发工程师，请为我开发一个基于 Scrapy 的网页爬虫微服务。

## 技术要求
1. 使用 Python 3.11+
2. 使用 Scrapy (官方库)
3. 使用 FastAPI 作为 Web API 框架
4. 使用 PostgreSQL 存储抓取结果
5. 使用 requirements.txt 管理依赖

## 功能需求
- 提供 HTTP API：
  - POST /crawl
    请求参数：{ "url": "https://example.com" }
    执行流程：
      a. 调用 Scrapy 爬虫抓取页面
      b. 提取 <title> 标签作为标题
      c. 提取 <p> 标签文本拼接为 content
      d. 存储到 PostgreSQL 表 pages
      e. 返回统一 JSON 响应
  - GET /health
    返回 {"status":"ok"}

- 响应格式统一，与 Colly 微服务一致。

## 数据库
同 Colly 微服务，统一使用 PostgreSQL，表结构相同。

## 项目结构
scrapy-service/
  ├── app/
  │   ├── main.py
  │   ├── crawler.py
  │   ├── db.py
  │   └── models.py
  ├── scrapy_app/
  │   ├── scrapy_app/spiders/basic_spider.py
  │   └── scrapy.cfg
  ├── requirements.txt
  ├── Dockerfile
  ├── docker-compose.yaml
  └── README.md

## Docker 要求
- 提供 Dockerfile 构建服务。
- 提供 docker-compose.yaml，包含：
  - scrapy-service
  - postgres 服务 (postgres:15, admin/secret, crawler_db)
- scrapy-service 使用 DATABASE_URL 连接数据库。

## 测试要求
- curl POST /crawl 返回 JSON 示例
- curl GET /health 返回 {"status":"ok"}
