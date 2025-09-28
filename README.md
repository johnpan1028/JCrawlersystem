# JCrawlersystem - 分布式爬虫平台

一个基于微服务架构的分布式网页爬虫平台，支持多种爬虫技术栈，提供智能调度、内容清洗和统一的API接口。

## 🚀 项目简介

JCrawlersystem 是一个现代化的爬虫平台，采用微服务架构设计，集成了四种主流的爬虫技术和完整的内容处理流水线：

### 🕷️ 爬虫服务层
- **Colly Service**: 基于 Go + Gin + Colly 的高性能轻量级爬虫
- **Scrapy Service**: 基于 Python + FastAPI + Scrapy 的企业级爬虫
- **Crawlee Service**: 基于 Node.js + Express + Crawlee 的现代爬虫
- **Playwright Service**: 基于 Python + FastAPI + Playwright 的浏览器自动化爬虫

### 🎯 编排调度层
- **Orchestrator Service**: 智能调度服务，支持健康检查、服务回退和强制路由

### 🔧 内容处理流水线
- **Content Extractor Service**: 内容提取和结构化处理
- **Noise Filter Service**: 噪声过滤和内容清洗
- **Field Extractor Service**: 结构化字段提取（价格、作者、时间等）
- **Dedup Service**: 内容去重和相似度检测
- **Summarizer Classifier Service**: 内容摘要生成和分类标签

## 📁 项目结构

```
JCrawlersystem/
├── orchestrator-service/       # 智能调度编排服务
│   ├── app/
│   │   ├── main.py            # FastAPI 主程序
│   │   ├── router.py          # 路由和调度逻辑
│   │   ├── database.py        # 数据库操作
│   │   └── utils.py           # 工具函数
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile             # Docker 镜像配置
├── colly-service/              # Go + Gin + Colly 微服务
│   ├── main.go                # 主程序入口
│   ├── crawler.go             # 爬虫逻辑
│   ├── db.go                  # 数据库操作
│   ├── go.mod                 # Go 模块依赖
│   └── Dockerfile             # Docker 镜像配置
├── scrapy-service/             # Python + FastAPI + Scrapy 微服务
│   ├── app/                   # FastAPI 应用
│   ├── scrapy_app/            # Scrapy 项目
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile             # Docker 镜像配置
├── crawlee-service/            # Node.js + Express + Crawlee 微服务
│   ├── src/                   # TypeScript 源码
│   ├── package.json           # Node.js 依赖
│   ├── tsconfig.json          # TypeScript 配置
│   └── Dockerfile             # Docker 镜像配置
├── playwright-service/         # Python + FastAPI + Playwright 微服务
│   ├── app/                   # FastAPI 应用
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile             # Docker 镜像配置
├── content-extractor-service/  # 内容提取服务
│   ├── app/                   # FastAPI 应用
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile             # Docker 镜像配置
├── noise-filter-service/       # 噪声过滤服务
│   ├── app/                   # FastAPI 应用
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile             # Docker 镜像配置
├── field-extractor-service/    # 字段提取服务
│   ├── app/                   # FastAPI 应用
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile             # Docker 镜像配置
├── dedup-service/              # 去重服务
│   ├── app/                   # FastAPI 应用
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile             # Docker 镜像配置
├── summarizer-classifier-service/ # 摘要分类服务
│   ├── app/                   # FastAPI 应用
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile             # Docker 镜像配置
├── database/                   # 数据库相关
│   ├── models.py              # ORM 模型定义
│   ├── schema.sql             # 数据库架构
│   └── migrations/            # 数据库迁移
├── tests/                      # 测试套件
│   ├── test_integration.py    # 集成测试
│   ├── test_services.py       # 服务测试
│   └── locustfile.py          # 性能测试
├── docker-compose.yaml         # 容器编排配置
├── init.sql                   # 数据库初始化脚本
└── README.md                  # 项目文档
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

## 🚀 快速开始

### 1. 环境要求

- Docker & Docker Compose
- Git

### 2. 启动系统

```bash
# 克隆项目
git clone https://github.com/johnpan1028/JCrawlersystem.git
cd JCrawlersystem

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps
```

### 3. 验证服务

```bash
# 检查服务健康状态
curl http://localhost:8000/health
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
curl http://localhost:8004/health

# 检查内容处理服务
curl http://localhost:8005/health
curl http://localhost:8006/health
curl http://localhost:8007/health
curl http://localhost:8008/health
curl http://localhost:8009/health
```

### 4. 开始爬取

```bash
# 通过编排服务提交爬取任务
curl -X POST "http://localhost:8000/crawl" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "force_service": "auto"
  }'

# 查看爬取结果
curl "http://localhost:8000/results?url=https://example.com"
```

## 📡 API 接口

### 统一API接口

#### 编排服务 API (端口 8000)

**提交爬取任务**
```bash
POST /crawl
Content-Type: application/json

{
  "url": "https://example.com",
  "force_service": "auto|colly|scrapy|crawlee|playwright"
}
```

**查询爬取结果**
```bash
GET /results?url=https://example.com
```

**健康检查**
```bash
GET /health
```

#### 爬虫服务 API (端口 8001-8004)

**爬取接口**
```bash
POST /crawl
Content-Type: application/json

{
  "url": "https://example.com"
}
```

**健康检查**
```bash
GET /health
```

#### 内容处理服务 API (端口 8005-8009)

**处理接口**
```bash
POST /process
Content-Type: application/json

{
  "raw_page_id": 123,
  "content": "页面内容...",
  "url": "https://example.com"
}
```

**健康检查**
```bash
GET /health
```

## 📊 服务端口

| 服务 | 端口 | 描述 |
|------|------|------|
| **编排服务** | 8000 | 智能调度和任务编排 |
| **爬虫服务** | | |
| Colly Service | 8001 | Go + Colly 轻量级爬虫 |
| Scrapy Service | 8002 | Python + Scrapy 专业爬虫 |
| Crawlee Service | 8003 | Node.js + Crawlee 现代爬虫 |
| Playwright Service | 8004 | Python + Playwright 浏览器自动化 |
| **内容处理服务** | | |
| Content Extractor | 8005 | 内容提取和清理 |
| Noise Filter | 8006 | 噪声过滤 |
| Field Extractor | 8007 | 结构化字段提取 |
| Dedup Service | 8008 | 内容去重 |
| Summarizer Classifier | 8009 | 摘要生成和分类 |
| **数据库** | 5432 | PostgreSQL 数据库 |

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

## 🗄️ 数据库架构

### 核心表结构

#### raw_pages (原始页面)
```sql
CREATE TABLE raw_pages (
    id SERIAL PRIMARY KEY,
    url TEXT NOT NULL,
    source VARCHAR(50) NOT NULL,  -- colly, scrapy, crawlee, playwright
    status VARCHAR(20) DEFAULT 'pending',  -- pending, completed, failed
    content_raw TEXT,
    title TEXT,
    content_len INTEGER,
    page_metadata JSONB,
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### clean_pages (清理后页面)
```sql
CREATE TABLE clean_pages (
    id SERIAL PRIMARY KEY,
    raw_page_id INTEGER REFERENCES raw_pages(id),
    content_clean TEXT,
    summary TEXT,
    tags TEXT[],
    quality_score FLOAT,
    structured_fields JSONB,
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### dedup_records (去重记录)
```sql
CREATE TABLE dedup_records (
    id SERIAL PRIMARY KEY,
    raw_page_id INTEGER REFERENCES raw_pages(id),
    duplicate_of INTEGER REFERENCES raw_pages(id),
    similarity_score FLOAT,
    detection_method VARCHAR(50),
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 连接数据库

```bash
# 使用 Docker 连接
docker exec -it jcrawlersystem-postgres-1 psql -U crawler -d crawler_db

# 或使用本地客户端
psql -h localhost -p 5432 -U crawler -d crawler_db
```

### 常用查询示例

```sql
-- 查看爬取统计
SELECT source, status, COUNT(*) as count 
FROM raw_pages 
GROUP BY source, status;

-- 查看清理后的页面
SELECT rp.url, cp.summary, cp.quality_score, cp.tags
FROM raw_pages rp
JOIN clean_pages cp ON rp.id = cp.raw_page_id
WHERE cp.quality_score > 0.5
ORDER BY cp.processed_at DESC;

-- 查看去重情况
SELECT COUNT(*) as total_pages,
       COUNT(DISTINCT CASE WHEN dr.duplicate_of IS NULL THEN rp.id END) as unique_pages,
       COUNT(dr.id) as duplicates
FROM raw_pages rp
LEFT JOIN dedup_records dr ON rp.id = dr.raw_page_id;
```

## 🔧 开发指南

### 本地开发环境

#### 1. 启动核心服务
```bash
# 启动数据库和编排服务
docker-compose up -d postgres orchestrator-service

# 查看日志
docker-compose logs -f orchestrator-service
```

#### 2. 本地运行微服务

**Colly 服务 (Go)**
```bash
cd colly-service
go mod tidy
go run main.go
```

**Scrapy 服务 (Python)**
```bash
cd scrapy-service
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8002
```

**Crawlee 服务 (Node.js)**
```bash
cd crawlee-service
npm install
npm run dev
```

**Playwright 服务 (Python)**
```bash
cd playwright-service
pip install -r requirements.txt
playwright install
uvicorn app.main:app --host 0.0.0.0 --port 8004
```

**内容处理服务 (Python)**
```bash
cd content-extractor-service
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8005

# 其他处理服务类似...
```

### 添加新的微服务

1. **创建服务目录**
   ```bash
   mkdir new-service
   cd new-service
   ```

2. **实现统一接口**
   - `POST /crawl` - 爬取接口
   - `GET /health` - 健康检查
   - 统一响应格式

3. **添加到 docker-compose.yaml**
   ```yaml
   new-service:
     build: ./new-service
     ports:
       - "8010:8000"
     environment:
       - DATABASE_URL=postgresql://crawler:password@postgres:5432/crawler_db
     depends_on:
       - postgres
   ```

4. **更新编排服务**
   - 在 `orchestrator-service/app/router.py` 中添加服务配置
   - 实现健康检查和负载均衡逻辑

### 测试

#### 单元测试
```bash
# Python 服务
cd scrapy-service
python -m pytest tests/

# Go 服务
cd colly-service
go test ./...

# Node.js 服务
cd crawlee-service
npm test
```

#### 集成测试
```bash
# 启动所有服务
docker-compose up -d

# 运行集成测试
python tests/test_integration.py
```

#### 性能测试
```bash
# 使用 Locust 进行负载测试
pip install locust
locust -f tests/locustfile.py --host=http://localhost:8000
```

## 🚀 未来扩展计划

### 已完成 ✅
- [x] **智能编排服务** - 实现服务选择和健康检查
- [x] **内容处理流水线** - 内容提取、去噪、去重、摘要分类
- [x] **数据库架构优化** - 多表结构和关系设计
- [x] **服务健康监控** - 自动故障转移和负载均衡

### 开发中 🚧
- [ ] **调度器服务** - 定时任务和批量爬取
- [ ] **AI 策略引擎** - 智能选择最优爬虫策略
- [ ] **数据查询 API** - RESTful 数据访问接口
- [ ] **管理后台** - Web 界面管理和监控

### 计划中 📋
- [ ] **消息队列集成** - Redis/RabbitMQ 异步处理
- [ ] **分布式部署** - Kubernetes 支持
- [ ] **数据导出功能** - CSV/JSON/XML 格式导出
- [ ] **API 限流和认证** - 安全访问控制
- [ ] **实时监控面板** - Grafana + Prometheus
- [ ] **机器学习模型** - 内容质量评估和分类优化

## 📊 监控和日志

### 服务状态监控

```bash
# 查看所有服务状态
docker-compose ps

# 查看服务日志
docker-compose logs -f orchestrator-service
docker-compose logs -f colly-service
docker-compose logs -f scrapy-service
docker-compose logs -f crawlee-service
docker-compose logs -f playwright-service

# 查看内容处理服务日志
docker-compose logs -f content-extractor-service
docker-compose logs -f noise-filter-service
docker-compose logs -f field-extractor-service
docker-compose logs -f dedup-service
docker-compose logs -f summarizer-classifier-service

# 查看数据库日志
docker-compose logs -f postgres
```

### 健康检查

```bash
# 检查所有服务健康状态
curl http://localhost:8000/health  # 编排服务
curl http://localhost:8001/health  # Colly
curl http://localhost:8002/health  # Scrapy
curl http://localhost:8003/health  # Crawlee
curl http://localhost:8004/health  # Playwright
curl http://localhost:8005/health  # Content Extractor
curl http://localhost:8006/health  # Noise Filter
curl http://localhost:8007/health  # Field Extractor
curl http://localhost:8008/health  # Dedup
curl http://localhost:8009/health  # Summarizer Classifier
```

### 性能指标

```bash
# 查看容器资源使用情况
docker stats

# 查看数据库连接数
docker exec -it jcrawlersystem-postgres-1 psql -U crawler -d crawler_db -c "SELECT count(*) FROM pg_stat_activity;"

# 查看爬取统计
docker exec -it jcrawlersystem-postgres-1 psql -U crawler -d crawler_db -c "SELECT source, status, COUNT(*) FROM raw_pages GROUP BY source, status;"
```

### 故障排查

```bash
# 重启单个服务
docker-compose restart orchestrator-service

# 重建服务
docker-compose up -d --build orchestrator-service

# 查看详细错误日志
docker-compose logs --tail=100 orchestrator-service

# 进入容器调试
docker exec -it jcrawlersystem-orchestrator-service-1 /bin/bash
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