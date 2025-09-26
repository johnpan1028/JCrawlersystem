# Crawlee Web Crawler Service

基于 Node.js + Express + Crawlee + PostgreSQL 的网页爬虫微服务。

## 技术栈

- **Node.js 20+**: JavaScript 运行时
- **TypeScript**: 类型安全的 JavaScript
- **Express**: Web 框架
- **Crawlee**: 网页爬虫框架
- **Playwright**: 浏览器自动化
- **PostgreSQL**: 关系型数据库
- **Docker**: 容器化部署

## 功能特性

- ✅ 网页内容爬取（标题、段落文本）
- ✅ PostgreSQL 数据存储
- ✅ RESTful API 接口
- ✅ 健康检查端点
- ✅ Docker 容器化部署
- ✅ 优雅关闭处理
- ✅ 错误处理和日志记录
- ✅ CORS 支持

## API 接口

### POST /crawl

爬取指定 URL 的网页内容。

**请求体:**
```json
{
  "url": "https://example.com"
}
```

**成功响应:**
```json
{
  "url": "https://example.com",
  "title": "Example Domain",
  "content": "This domain is for use in illustrative examples...",
  "source": "crawlee",
  "timestamp": "2024-01-20T10:30:00.000Z"
}
```

**错误响应:**
```json
{
  "error": "Failed to crawl page: Invalid URL"
}
```

### GET /health

健康检查接口。

**响应:**
```json
{
  "status": "ok"
}
```

### GET /

服务信息接口。

**响应:**
```json
{
  "service": "Crawlee Web Crawler Service",
  "version": "1.0.0",
  "description": "A web crawler microservice based on Crawlee and Express",
  "endpoints": {
    "POST /crawl": "Crawl a web page",
    "GET /health": "Health check",
    "GET /": "Service information"
  },
  "timestamp": "2024-01-20T10:30:00.000Z"
}
```

## 数据库结构

### pages 表

| 字段 | 类型 | 描述 |
|------|------|------|
| id | SERIAL | 主键 |
| url | VARCHAR(2048) | 页面 URL（唯一） |
| title | TEXT | 页面标题 |
| content | TEXT | 页面内容 |
| source | VARCHAR(50) | 数据源（默认: crawlee） |
| timestamp | TIMESTAMP | 爬取时间 |
| created_at | TIMESTAMP | 创建时间 |

## 快速开始

### 环境要求

- Node.js 20+
- PostgreSQL 12+
- Docker & Docker Compose（可选）

### 本地开发

1. **克隆项目**
   ```bash
   cd crawlee-service
   ```

2. **安装依赖**
   ```bash
   npm install
   ```

3. **配置环境变量**
   ```bash
   # 创建 .env 文件
   echo "DATABASE_URL=postgresql://username:password@localhost:5432/crawlee_db" > .env
   echo "PORT=8003" >> .env
   ```

4. **启动 PostgreSQL**
   ```bash
   # 使用 Docker
   docker run -d \
     --name crawlee-postgres \
     -e POSTGRES_DB=crawlee_db \
     -e POSTGRES_USER=crawlee_user \
     -e POSTGRES_PASSWORD=crawlee_password \
     -p 5432:5432 \
     postgres:15-alpine
   ```

5. **运行开发服务器**
   ```bash
   npm run dev
   ```

6. **测试接口**
   ```bash
   # 健康检查
   curl http://localhost:8003/health
   
   # 爬取网页
   curl -X POST http://localhost:8003/crawl \
     -H "Content-Type: application/json" \
     -d '{"url": "https://example.com"}'
   ```

### Docker 部署

1. **使用 Docker Compose**
   ```bash
   docker-compose up -d
   ```

2. **查看服务状态**
   ```bash
   docker-compose ps
   ```

3. **查看日志**
   ```bash
   docker-compose logs -f crawlee-service
   ```

4. **停止服务**
   ```bash
   docker-compose down
   ```

### 生产部署

1. **构建镜像**
   ```bash
   docker build -t crawlee-service:latest .
   ```

2. **运行容器**
   ```bash
   docker run -d \
     --name crawlee-service \
     -p 8003:8003 \
     -e DATABASE_URL=postgresql://user:pass@host:5432/db \
     crawlee-service:latest
   ```

## 开发脚本

```bash
# 开发模式（热重载）
npm run dev

# 构建项目
npm run build

# 生产模式
npm start

# 类型检查
npm run test
```

## 环境变量

| 变量名 | 描述 | 默认值 |
|--------|------|--------|
| `PORT` | 服务端口 | `8003` |
| `DATABASE_URL` | PostgreSQL 连接字符串 | 必填 |
| `NODE_ENV` | 运行环境 | `development` |

## 项目结构

```
crawlee-service/
├── src/
│   ├── index.ts          # Express 服务器主文件
│   ├── crawler.ts        # Crawlee 爬虫逻辑
│   ├── db.ts            # 数据库连接和操作
│   └── logger.ts        # 日志工具
├── dist/                # 编译输出目录
├── logs/                # 日志文件目录
├── package.json         # 项目配置
├── tsconfig.json        # TypeScript 配置
├── Dockerfile           # Docker 镜像配置
├── docker-compose.yaml  # Docker Compose 配置
├── init.sql            # 数据库初始化脚本
└── README.md           # 项目文档
```

## 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查 `DATABASE_URL` 环境变量
   - 确认 PostgreSQL 服务正在运行
   - 验证数据库用户权限

2. **Playwright 浏览器下载失败**
   - 在 Docker 环境中使用系统 Chromium
   - 检查网络连接和防火墙设置

3. **端口占用**
   - 修改 `PORT` 环境变量
   - 检查其他服务是否占用端口

### 日志查看

```bash
# Docker 环境
docker-compose logs -f crawlee-service

# 本地开发
tail -f logs/app.log
```

## 性能优化

- 数据库连接池配置
- 爬虫并发控制
- 内存使用监控
- 缓存策略实施

## 安全考虑

- 输入验证和清理
- SQL 注入防护
- 速率限制
- HTTPS 强制使用

## 贡献指南

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建 Pull Request

## 许可证

MIT License

## 更新日志

### v1.0.0 (2024-01-20)
- 初始版本发布
- 基础爬虫功能
- PostgreSQL 数据存储
- Docker 容器化支持