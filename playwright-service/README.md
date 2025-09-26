# Playwright 爬虫微服务

基于 Python + FastAPI + Playwright 的网页爬虫微服务，用于抓取网页内容并存储到 PostgreSQL 数据库。

## 技术栈

- **Python 3.11+**
- **FastAPI** - Web API 框架
- **Playwright** - 浏览器自动化库
- **PostgreSQL** - 数据库
- **asyncpg** - 异步 PostgreSQL 驱动
- **Docker** - 容器化部署

## 功能特性

- 🚀 基于 Playwright 的高性能网页爬取
- 📊 支持 JavaScript 渲染的动态页面
- 💾 自动存储爬取结果到 PostgreSQL
- 🔄 RESTful API 接口
- 🐳 Docker 容器化部署
- 📝 完整的日志记录

## 项目结构

```
playwright-service/
├── app/
│   ├── main.py          # FastAPI 主应用
│   ├── crawler.py       # Playwright 爬虫模块
│   └── db.py           # 数据库操作模块
├── requirements.txt     # Python 依赖
├── Dockerfile          # Docker 构建文件
├── docker-compose.yaml # Docker Compose 配置
├── init.sql           # 数据库初始化脚本
├── .env               # 环境变量配置
└── README.md          # 项目文档
```

## API 接口

### POST /crawl

爬取指定 URL 的页面内容。

**请求参数：**
```json
{
  "url": "https://example.com"
}
```

**响应示例：**
```json
{
  "id": 1,
  "url": "https://example.com",
  "title": "Example Domain",
  "content": "This domain is for use in illustrative examples...",
  "message": "页面爬取成功"
}
```

### GET /health

健康检查接口。

**响应示例：**
```json
{
  "status": "ok"
}
```

## 快速开始

### 使用 Docker Compose（推荐）

1. 克隆项目并进入目录：
```bash
cd playwright-service
```

2. 启动服务：
```bash
docker-compose up -d
```

3. 服务将在 http://localhost:8004 启动

### 本地开发

1. 安装 Python 依赖：
```bash
pip install -r requirements.txt
```

2. 安装 Playwright 浏览器：
```bash
playwright install chromium
```

3. 启动 PostgreSQL 数据库（或使用 Docker）：
```bash
docker run -d --name postgres \
  -e POSTGRES_USER=admin \
  -e POSTGRES_PASSWORD=secret \
  -e POSTGRES_DB=crawler_db \
  -p 5432:5432 \
  postgres:15
```

4. 设置环境变量：
```bash
export DATABASE_URL=postgresql://admin:secret@localhost:5432/crawler_db
```

5. 启动服务：
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8004 --reload
```

## 使用示例

### 爬取页面

```bash
curl -X POST "http://localhost:8004/crawl" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

### 健康检查

```bash
curl "http://localhost:8004/health"
```

## 环境变量

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| `DATABASE_URL` | PostgreSQL 连接字符串 | `postgresql://admin:secret@localhost:5432/crawler_db` |
| `PORT` | 服务端口 | `8004` |
| `HOST` | 服务主机 | `0.0.0.0` |
| `LOG_LEVEL` | 日志级别 | `INFO` |

## 数据库表结构

### pages 表

| 字段 | 类型 | 描述 |
|------|------|------|
| `id` | SERIAL | 主键 |
| `url` | VARCHAR(2048) | 页面 URL |
| `title` | TEXT | 页面标题 |
| `content` | TEXT | 页面内容 |
| `created_at` | TIMESTAMP | 创建时间 |

## 开发说明

### 添加新功能

1. 在 `app/crawler.py` 中扩展爬虫功能
2. 在 `app/main.py` 中添加新的 API 端点
3. 在 `app/db.py` 中添加数据库操作

### 测试

```bash
# 运行测试
pytest

# 代码格式化
black app/

# 类型检查
mypy app/
```

## 故障排除

### 常见问题

1. **Playwright 浏览器安装失败**
   ```bash
   playwright install chromium
   playwright install-deps chromium
   ```

2. **数据库连接失败**
   - 检查 `DATABASE_URL` 环境变量
   - 确保 PostgreSQL 服务正在运行

3. **Docker 构建失败**
   - 检查 Docker 版本
   - 清理 Docker 缓存：`docker system prune`

## 许可证

MIT License