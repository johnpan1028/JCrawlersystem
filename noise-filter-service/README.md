# Noise Filter Service

一个基于 FastAPI 的文本噪音过滤微服务，使用 jusText 库去除网页内容中的噪音，只保留正文内容。

## 功能特性

- 🚀 基于 FastAPI 构建的高性能 Web API
- 🧹 使用 jusText 算法智能去除网页噪音
- 📝 支持中英文文本处理
- 🐳 Docker 容器化部署
- 📊 提供健康检查接口
- 📋 完整的 API 文档（Swagger UI）

## 技术栈

- **Web 框架**: FastAPI + uvicorn
- **文本处理**: jusText + lxml
- **容器化**: Docker
- **Python 版本**: 3.11+

## 项目结构

```
noise-filter-service/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI 主应用
│   └── cleaner.py       # 文本清理模块
├── requirements.txt     # Python 依赖
├── Dockerfile          # Docker 配置
└── README.md           # 项目说明
```

## 快速开始

### 本地开发

1. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

2. **启动服务**
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

3. **访问 API 文档**
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

### Docker 部署

1. **构建镜像**
   ```bash
   docker build -t noise-filter-service .
   ```

2. **运行容器**
   ```bash
   docker run -d -p 8000:8000 --name noise-filter noise-filter-service
   ```

## API 接口

### POST /filter

过滤文本噪音，提取正文内容。

**请求体**:
```json
{
  "url": "https://example.com/article",
  "clean_text": "<html><body><h1>标题</h1><p>正文内容</p><div class='ads'>广告</div></body></html>"
}
```

**响应体**:
```json
{
  "url": "https://example.com/article",
  "filtered_text": "标题\n\n正文内容",
  "tool": "jusText"
}
```

### GET /health

健康检查接口。

**响应体**:
```json
{
  "status": "healthy",
  "service": "noise-filter-service"
}
```

## 使用示例

### cURL 示例

```bash
curl -X POST "http://localhost:8000/filter" \
     -H "Content-Type: application/json" \
     -d '{
       "url": "https://example.com",
       "clean_text": "<html><body><h1>新闻标题</h1><p>这是正文内容。</p><div class='sidebar'>侧边栏广告</div></body></html>"
     }'
```

### Python 示例

```python
import requests

url = "http://localhost:8000/filter"
data = {
    "url": "https://example.com",
    "clean_text": "<html><body><h1>标题</h1><p>正文</p></body></html>"
}

response = requests.post(url, json=data)
result = response.json()
print(result["filtered_text"])
```

## 配置说明

### jusText 参数

文本清理器使用以下 jusText 参数：

- `length_low`: 70 - 短段落长度阈值
- `length_high`: 200 - 长段落长度阈值
- `stopwords_low`: 0.30 - 停用词低阈值
- `stopwords_high`: 0.32 - 停用词高阈值
- `max_link_density`: 0.2 - 最大链接密度
- `max_heading_distance`: 200 - 最大标题距离

### 环境变量

- `PYTHONPATH`: 设置为 `/app`
- `PYTHONDONTWRITEBYTECODE`: 禁用 .pyc 文件生成
- `PYTHONUNBUFFERED`: 禁用输出缓冲

## 监控和日志

服务提供详细的日志记录：

- 请求处理日志
- 错误异常日志
- 文本处理统计

## 性能优化

- 使用 Python 3.11 slim 镜像减少容器大小
- 非 root 用户运行提高安全性
- 健康检查确保服务可用性
- 备用清理算法保证服务稳定性

## 故障排除

### 常见问题

1. **依赖安装失败**
   - 确保系统已安装 gcc、g++、libxml2-dev、libxslt-dev

2. **文本处理失败**
   - 服务会自动使用备用清理方法
   - 检查输入文本格式是否正确

3. **容器启动失败**
   - 检查端口 8000 是否被占用
   - 查看容器日志：`docker logs noise-filter`

## 开发指南

### 添加新的清理算法

1. 在 `cleaner.py` 中添加新的清理方法
2. 更新 `TextCleaner` 类
3. 修改 API 响应中的 `tool` 字段

### 扩展 API 功能

1. 在 `main.py` 中添加新的路由
2. 定义相应的 Pydantic 模型
3. 更新 API 文档

## 许可证

MIT License

## 贡献

欢迎提交 Issue 和