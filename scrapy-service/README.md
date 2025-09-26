# Scrapy Web Crawler Service

基于 Python + FastAPI + Scrapy 的网页爬虫微服务，提供 HTTP API 接口用于网页内容抓取和存储。

## 技术栈

- **Python 3.11+**: 编程语言
- **FastAPI**: Web 框架，提供 HTTP API
- **Scrapy**: 网页爬虫框架
- **PostgreSQL**: 数据库存储
- **Docker**: 容器化部署
- **Uvicorn**: ASGI 服务器

## 功能特性

- ✅ HTTP API 接口 (`POST /crawl`, `GET /health`)
- ✅ 网页内容抓取（title 和 p 标签）
- ✅ PostgreSQL 数据存储
- ✅ 与 Colly 服务兼容的 API 格式
- ✅ Docker 容器化部署
- ✅ 异步处理和连接池
- ✅ 错误处理和日志记录
- ✅ 健康检查接口

## 项目结构

```
scrapy-service/
├── app/                    # FastAPI 应用
│   ├── __init__.py
│   ├── main.py            # 主应用程序
│   ├── models.py          # 数据模型
│   ├── db.py              # 数据库操作
│   └── crawler.py         # 爬虫逻辑
├── scrapy_app/            # Scrapy 项目
│   ├── scrapy.cfg
│   └── scrapy_app/
│       ├── __init__.py
│       ├── settings.py    # Scrapy 配置
│       ├── items.py       # 数据项定义
│       ├── middlewares.py # 中间件
│       ├── pipelines.py   # 数据管道
│       └── spiders/       # 爬虫目录
│           └── __init__.py
├── requirements.txt       # Python 依赖
├── Dockerfile            # Docker 构建文件
├── docker-compose.yaml   # Docker Compose 配置
├── init.sql              # 数据库初始化脚本
├── .env                  # 环境变量配置
└── README.md             # 项目文档
```

## 快速开始

### 使用 Docker Compose（推荐）

1. **克隆项目**
   ```bash
   cd scrapy-service
   ```

2. **启动服务**
   ```bash
   docker-compose up -d
   ```

3. **检查服务状态**
   ```bash
   docker-compose ps
   ```

4. **查看日志**
   ```bash
   docker-compose logs -f scrapy-service
   ```

### 本地开发

1. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

2. **配置环境变量**
   ```bash
   cp .env.example .env
   # 编辑 .env 文件，配置数据库连接
   ```

3. **启动 PostgreSQL**
   ```bash
   docker run -d --name postgres \
     -e POSTGRES_DB=crawler_db \
     -e POSTGRES_USER=crawler_user \
     -e POSTGRES_PASSWORD=crawler_password \
     -p 5433:5432 postgres:15-alpine
   ```

4. **运行应用**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload
   ```

## API 接口

### 1. 爬取网页内容

**请求**
```http
POST /crawl
Content-Type: application/json

{
  "url": "https://example.com"
}
```

**成功响应**
```json
{
  "success": true,
  "data": {
    "url": "https://example.com",
    "title": "Example Domain",
    "content": "This domain is for use in illustrative examples in documents.",
    "source": "scrapy",
    "timestamp": "2024-01-20T10:30:00Z"
  }
}
```

**错误响应**
```json
{
  "success": false,
  "error": "Failed to crawl URL: Invalid URL format"
}
```

### 2. 健康检查

**请求**
```http
GET /health
```

**响应**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-20T10:30:00Z",
  "version": "1.0.0"
}
```

## 数据库表结构

```sql
CREATE TABLE pages (
    id SERIAL PRIMARY KEY,
    url VARCHAR(2048) NOT NULL,
    title TEXT,
    content TEXT,
    source VARCHAR(50) DEFAULT 'scrapy',
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

## 测试

### 1. 健康检查测试
```bash
curl -X GET http://localhost:8080/health
```

### 2. 爬取测试
```bash
curl -X POST http://localhost:8080/crawl \
  -H "Content-Type: application/json" \
  -d '{"url": "https://httpbin.org/html"}'
```

### 3. 使用 Python 测试
```python
import requests

# 健康检查
response = requests.get('http://localhost:8080/health')
print(response.json())

# 爬取网页
response = requests.post(
    'http://localhost:8080/crawl',
    json={'url': 'https://httpbin.org/html'}
)
print(response.json())
```

## 配置说明

### 环境变量

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| `DATABASE_URL` | PostgreSQL 连接字符串 | - |
| `HOST` | 服务监听地址 | `0.0.0.0` |
| `PORT` | 服务监听端口 | `8080` |
| `LOG_LEVEL` | 日志级别 | `INFO` |
| `DOWNLOAD_TIMEOUT` | 下载超时时间（秒） | `30` |
| `RETRY_TIMES` | 重试次数 | `2` |

### Scrapy 配置

主要配置项在 `scrapy_app/scrapy_app/settings.py` 中：

- `DOWNLOAD_DELAY`: 下载延迟
- `CONCURRENT_REQUESTS`: 并发请求数
- `USER_AGENT`: 用户代理
- `ROBOTSTXT_OBEY`: 是否遵守 robots.txt

## 部署

### Docker 部署

1. **构建镜像**
   ```bash
   docker build -t scrapy-service .
   ```

2. **运行容器**
   ```bash
   docker run -d \
     --name scrapy-service \
     -p 8080:8080 \
     -e DATABASE_URL=postgresql://user:pass@host:5432/db \
     scrapy-service
   ```

### 生产环境建议

1. **使用外部 PostgreSQL 数据库**
2. **配置日志收集和监控**
3. **设置适当的资源限制**
4. **使用 HTTPS 和反向代理**
5. **定期备份数据库**

## 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查 `DATABASE_URL` 配置
   - 确认 PostgreSQL 服务正在运行
   - 验证网络连接

2. **爬取失败**
   - 检查目标网站是否可访问
   - 验证 URL 格式是否正确
   - 查看应用日志获取详细错误信息

3. **性能问题**
   - 调整 Scrapy 并发设置
   - 增加数据库连接池大小
   - 监控系统资源使用情况

### 日志查看

```bash
# Docker Compose
docker-compose logs -f scrapy-service

# Docker 容器
docker logs -f scrapy-service
```

## 开发

### 代码格式化
```bash
pip install black isort
black app/
isort app/
```

### 运行测试
```bash
pip install pytest pytest-asyncio
pytest
```

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！