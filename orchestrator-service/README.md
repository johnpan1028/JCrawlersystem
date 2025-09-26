# Orchestrator Service

统一调度四个爬虫微服务的编排服务。

## 功能特性

- **智能路由**: 根据URL特征自动选择最适合的爬虫服务
- **健康检查**: 监控所有下游服务的健康状态
- **统一接口**: 提供一致的API接口和响应格式
- **容错处理**: 处理下游服务的超时和错误情况

## API 接口

### POST /crawl

爬取指定URL的内容。

**请求参数:**
```json
{
  "url": "https://example.com"
}
```

**响应格式:**
```json
{
  "url": "https://example.com",
  "title": "页面标题",
  "content": "页面内容",
  "source": "colly",
  "timestamp": "2025-01-26T12:34:56Z"
}
```

### GET /health

检查服务健康状态。

**响应格式:**
```json
{
  "status": "ok",
  "services": {
    "colly": "ok",
    "scrapy": "ok",
    "crawlee": "ok",
    "playwright": "ok"
  }
}
```

## 服务选择规则

- **静态页面** (默认) → colly-service
- **简单HTML页面** → scrapy-service
- **SPA/React/Vue应用** → crawlee-service
- **JS渲染复杂页面** → playwright-service

## 环境变量

```bash
COLLY_URL=http://colly-service:8000
SCRAPY_URL=http://scrapy-service:8000
CRAWLEE_URL=http://crawlee-service:8000
PLAYWRIGHT_URL=http://playwright-service:8000
```

## 本地开发

1. 安装依赖:
```bash
pip install -r requirements.txt
```

2. 启动服务:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Docker 部署

1. 构建镜像:
```bash
docker build -t orchestrator-service .
```

2. 运行容器:
```bash
docker run -p 8000:8000 orchestrator-service
```

## 测试

```bash
# 测试爬取接口
curl -X POST http://localhost:8000/crawl \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}'

# 测试健康检查
curl http://localhost:8000/health
```