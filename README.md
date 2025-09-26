# JCrawlersystem - 分布式爬虫平台

一个基于微服务架构的分布式网页爬虫平台，支持多种爬虫技术栈，提供统一的API接口和数据存储。

## 🚀 项目简介

JCrawlersystem 是一个现代化的爬虫平台，采用微服务架构设计，集成了四种主流的爬虫技术：

- **Colly Service**: 基于 Go + Gin + Colly 的高性能爬虫
- **Scrapy Service**: 基于 Python + FastAPI + Scrapy 的企业级爬虫
- **Crawlee Service**: 基于 Node.js + Express + Crawlee 的现代爬虫
- **Playwright Service**: 基于 Python + FastAPI + Playwright 的浏览器自动化爬虫

## 📁 项目结构

```
JCrawlersystem/
├── colly-service/          # Go + Gin + Colly 微服务
│   ├── main.go            # 主程序入口
│   ├── crawler.go         # 爬虫逻辑
│   ├── db.go              # 数据库操作
│   ├── go.mod             # Go 模块依赖
│   └── Dockerfile         # Docker 镜像配置
├── scrapy-service/         # Python + FastAPI + Scrapy 微服务
│   ├── app/               # FastAPI 应用
│   ├── scrapy_app/        # Scrapy 项目
│   ├── requirements.txt   # Python 依赖
│   └── Dockerfile         # Docker 镜像配置
├── crawlee-service/        # Node.js + Express + Crawlee 微服务
│   ├── src/               # TypeScript 源码
│   ├── package.json       # Node.js 依赖
│   ├── tsconfig.json      # TypeScript 配置
│   └── Dockerfile         # Docker 镜像配置
├── playwright-service/     # Python + FastAPI + Playwright 微服务
│   ├── app/               # FastAPI 应用
│   ├── requirements.txt   # Python 依赖
│   └── Dockerfile         # Docker 镜像配置
├── docker-compose.yaml     # 容器编排配置
├── init.sql               # 数据库初始化脚本
└── README.md              # 项目文档
```

## 🛠️ 技术栈

### 微服务技术栈
- **Colly Service**: Go 1.21+ + Gin + Colly + PostgreSQL
- **Scrapy Service**: Python 3.11+ + FastAPI + Scrapy + PostgreSQL
- **Crawlee Service**: Node.js 20+ + Express + Crawlee + Playwright + PostgreSQL
- **Playwright Service**: Python 3.11+ + FastAPI + Playwright + PostgreSQL

### 基础设施
- **数据库**: PostgreSQL 15
- **容器化**: Docker + Docker Compose
- **网络**: Docker Bridge Network

## 🚀 快速启动

### 前置要求
- Docker 20.0+
- Docker Compose 2.0+

### 启动服务

```bash
# 克隆项目
git clone <repository-url>
cd JCrawlersystem

# 构建并启动所有服务
docker-compose up --build

# 后台运行
docker-compose up --build -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 停止服务

```bash
# 停止所有服务
docker-compose down

# 停止服务并删除数据卷
docker-compose down -v
```

## 📡 API 接口

所有微服务都遵循统一的API契约：

### 服务端口映射
- **Colly Service**: http://localhost:8001
- **Scrapy Service**: http://localhost:8002
- **Crawlee Service**: http://localhost:8003
- **Playwright Service**: http://localhost:8004
- **PostgreSQL**: localhost:5432

### 统一API接口

#### 1. 爬取网页内容

**POST** `/crawl`

**请求参数:**
```json
{
  "url": "https://example.com"
}
```

**成功响应:**
```json
{
  "url": "https://example.com",
  "title": "页面标题",
  "content": "页面内容",
  "source": "colly-service",
  "timestamp": "2025-01-25T12:34:56Z"
}
```

**失败响应:**
```json
{
  "error": "错误信息"
}
```

#### 2. 健康检查

**GET** `/health`

**响应:**
```json
{
  "status": "ok"
}
```

### API 使用示例

```bash
# 使用 Colly 服务爬取页面
curl -X POST http://localhost:8001/crawl \
  -H "Content-Type: application/json" \
  -d '{"url": "https://httpbin.org/html"}'

# 使用 Scrapy 服务爬取页面
curl -X POST http://localhost:8002/crawl \
  -H "Content-Type: application/json" \
  -d '{"url": "https://httpbin.org/html"}'

# 使用 Crawlee 服务爬取页面
curl -X POST http://localhost:8003/crawl \
  -H "Content-Type: application/json" \
  -d '{"url": "https://httpbin.org/html"}'

# 使用 Playwright 服务爬取页面
curl -X POST http://localhost:8004/crawl \
  -H "Content-Type: application/json" \
  -d '{"url": "https://httpbin.org/html"}'

# 健康检查
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
curl http://localhost:8004/health
```

## 🗄️ 数据库

### 连接信息
- **主机**: localhost
- **端口**: 5432
- **数据库**: crawler_db
- **用户名**: admin
- **密码**: secret
- **连接URL**: `postgres://admin:secret@localhost:5432/crawler_db`

### 数据表结构

```sql
CREATE TABLE IF NOT EXISTS pages (
    id SERIAL PRIMARY KEY,
    url TEXT NOT NULL,
    title TEXT,
    content TEXT,
    source TEXT NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW()
);
```

### 数据库操作示例

```bash
# 连接数据库
docker exec -it crawler_postgres psql -U admin -d crawler_db

# 查看所有爬取记录
SELECT * FROM pages ORDER BY timestamp DESC LIMIT 10;

# 按来源统计
SELECT source, COUNT(*) FROM pages GROUP BY source;

# 查看最近爬取的页面
SELECT url, title, source, timestamp FROM pages 
WHERE timestamp > NOW() - INTERVAL '1 hour' 
ORDER BY timestamp DESC;
```

## 🔧 开发指南

### 本地开发

每个微服务都可以独立开发和测试：

```bash
# Colly Service (Go)
cd colly-service
go mod tidy
go run .

# Scrapy Service (Python)
cd scrapy-service
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002

# Crawlee Service (Node.js)
cd crawlee-service
npm install
npm run dev

# Playwright Service (Python)
cd playwright-service
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8004
```

### 添加新微服务

要添加新的微服务，请遵循以下规范：

1. **API契约**: 必须实现 `POST /crawl` 和 `GET /health` 接口
2. **数据格式**: 返回数据必须包含 `url`, `title`, `content`, `source`, `timestamp` 字段
3. **数据库**: 使用统一的PostgreSQL数据库和`pages`表
4. **环境变量**: 通过 `DATABASE_URL` 连接数据库
5. **Docker**: 提供 Dockerfile 和相应的 docker-compose 配置

## 🚀 未来扩展计划

### 1. 调度服务 (Scheduler Service)
- 定时任务调度
- 爬取任务队列管理
- 分布式任务分发
- 任务优先级控制

### 2. AI 策略层 (AI Strategy Layer)
- 智能反爬虫策略
- 内容质量评估
- 自动化数据清洗
- 爬取策略优化

### 3. 数据查询 API (Data Query API)
- RESTful 数据查询接口
- 数据统计和分析
- 数据导出功能
- 实时数据监控

### 4. 管理控制台 (Admin Dashboard)
- Web 管理界面
- 服务监控和告警
- 配置管理
- 日志查看和分析

### 5. 消息队列集成
- Redis/RabbitMQ 集成
- 异步任务处理
- 事件驱动架构
- 服务间通信优化

## 📊 监控和日志

### 服务监控

```bash
# 查看所有服务状态
docker-compose ps

# 查看特定服务日志
docker-compose logs -f colly-service
docker-compose logs -f scrapy-service
docker-compose logs -f crawlee-service
docker-compose logs -f playwright-service

# 查看数据库日志
docker-compose logs -f postgres
```

### 性能指标

```bash
# 查看容器资源使用情况
docker stats

# 查看数据库连接数
docker exec crawler_postgres psql -U admin -d crawler_db -c "SELECT count(*) FROM pg_stat_activity;"
```

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 📞 联系方式

如有问题或建议，请通过以下方式联系：

- 项目Issues: [GitHub Issues](https://github.com/your-repo/JCrawlersystem/issues)
- 邮箱: your-email@example.com

---

**注意**: 请确保在生产环境中修改默认的数据库密码和其