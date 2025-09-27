# Content Extractor Service

基于 FastAPI 和 Newspaper3k 的网页内容提取微服务。

## 功能特性

- 🚀 基于 FastAPI 构建的高性能 Web API
- 📰 使用 Newspaper3k 进行智能内容提取
- 🔍 提取网页标题、正文内容和主图
- 🏥 内置健康检查接口
- 📝 完整的 API 文档（Swagger UI）
- 🐳 Docker 容器化支持
- 📊 请求日志和错误处理

## 技术栈

- **框架**: FastAPI 0.104.1
- **服务器**: Uvicorn 0.24.0
- **内容提取**: Newspaper3k 0.2.8
- **数据验证**: Pydantic 2.5.0
- **容器化**: Docker

## 项目结构

```
content-extractor-service/
├── app/
│   ├── __init__.py          # 包初始化文件
│   ├── main.py              # FastAPI 主应用
│   ├── models.py            # Pydantic 数据模型
│   └── extractor.py         # 内容提取逻辑
├── requirements.txt         # Python 依赖
├── Dockerfile              # Docker 构建文件
└── README.md               # 项目文档
```

## 快速开始

### 本地开发

1. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

2. **下载 NLTK 数据**
   ```bash
   python -c "import nltk; nltk.download('punkt')"
   ```

3. **启动服务**
   ```bash
   cd app
   uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```

4. **访问服务**
   - API 文档: http://localhost:8000/docs
   - ReDoc 文档: http://localhost:8000/redoc
   - 健康检查: http://localhost:8000/health

### Docker 部署

1. **构建镜像**
   ```bash
   docker build -t content-extractor-service .
   ```

2. **运行容器**
   ```bash
   docker run -d -p 8000:8000 --name content-extractor content-extractor-service
   ```

3. **查看日志**
   ```bash
   docker logs content-extractor
   ```

## API 接口

### 1. 内容提取 - POST /clean

从 HTML 内容中提取结构化信息。

**请求体:**
```json
{
  "url": "https://example.com/article",
  "raw_html": "<html><head><title>示例文章</title></head><body><p>这是文章内容...</p></body></html>"
}
```

**响应:**
```json
{
  "url": "https://example.com/article",
  "title": "示例文章",
  "clean_text": "这是文章内容...",
  "image": "https://example.com/image.jpg",
  "tool": "newspaper3k"
}
```

### 2. 健康检查 - GET /health

检查服务运行状态。

**响应:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### 3. 服务信息 - GET /

获取服务基本信息。

**响应:**
```json
{
  "service": "Content Extractor Service",
  "version": "1.0.0",
  "description": "基于 Newspaper3k 的网页内容提取微服务",
  "endpoints": {
    "health": "/health",
    "clean": "/clean",
    "docs": "/docs",
    "redoc": "/redoc"
  }
}
```

## 使用示例

### cURL 示例

```bash
# 内容提取
curl -X POST "http://localhost:8000/clean" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/article",
    "raw_html": "<html><head><title>测试文章</title></head><body><h1>标题</h1><p>这是正文内容。</p></body></html>"
  }'

# 健康检查
curl "http://localhost:8000/health"
```

### Python 示例

```python
import requests

# 内容提取
response = requests.post(
    "http://localhost:8000/clean",
    json={
        "url": "https://example.com/article",
        "raw_html": "<html><head><title>测试文章</title></head><body><h1>标题</h1><p>这是正文内容。</p></body></html>"
    }
)

result = response.json()
print(f"标题: {result['title']}")
print(f"正文: {result['clean_text']}")
```

## 错误处理

服务提供完整的错误处理机制：

- **400 Bad Request**: 输入参数无效
- **500 Internal Server Error**: 服务内部错误

错误响应格式：
```json
{
  "error": "ValidationError",
  "message": "Invalid input parameters",
  "status_code": 400
}
```

## 日志记录

服务包含详细的日志记录：
- 请求/响应日志
- 错误日志
- 性能监控

## 性能优化

- 使用 uvicorn 作为 ASGI 服务器
- 异步请求处理
- 内存优化的 HTML 解析
- 容器化部署支持

## 开发说明

### 添加新功能

1. 在 `models.py` 中定义新的数据模型
2. 在 `extractor.py` 中实现提取逻辑
3. 在 `main.py` 中添加新的路由
4. 更新文档和测试

### 测试

```bash
# 运行服务后进行测试
python -m pytest tests/
```

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！

## 联系方式

如