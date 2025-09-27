# Summarizer Classifier Service

文本摘要和分类微服务，基于 FastAPI 和 HuggingFace Transformers 构建。

## 功能特性

- 🤖 **智能摘要**: 使用 T5 模型生成高质量文本摘要
- 🏷️ **自动分类**: 基于关键词的智能文本分类
- 🚀 **高性能**: FastAPI 异步处理，支持高并发
- 🐳 **容器化**: Docker 支持，易于部署
- 📊 **监控**: 内置健康检查和日志记录

## 技术栈

- **框架**: FastAPI + uvicorn
- **AI模型**: HuggingFace Transformers (T5)
- **语言**: Python 3.9+
- **容器**: Docker

## 项目结构

```
summarizer-classifier-service/
├── app/
│   ├── __init__.py          # Python 包初始化
│   ├── main.py              # FastAPI 主应用
│   └── nlp.py               # NLP 处理模块
├── requirements.txt         # Python 依赖
├── Dockerfile              # Docker 配置
└── README.md               # 项目文档
```

## 快速开始

### 本地开发

1. **安装依赖**
```bash
pip install -r requirements.txt
```

2. **启动服务**
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

3. **访问文档**
- API 文档: http://localhost:8000/docs
- 健康检查: http://localhost:8000/health

### Docker 部署

1. **构建镜像**
```bash
docker build -t summarizer-classifier-service .
```

2. **运行容器**
```bash
docker run -p 8000:8000 summarizer-classifier-service
```

### Docker Compose 部署

在项目根目录的 `docker-compose.yaml` 中已配置此服务：

```yaml
summarizer-classifier-service:
  build: ./summarizer-classifier-service
  container_name: summarizer-classifier-service
  ports:
    - "9005:8000"
```

启动整个系统：
```bash
docker-compose up -d
```

## API 接口

### POST /summarize

文本摘要和分类接口

**请求体:**
```json
{
  "url": "https://example.com/article",
  "clean_text": "这是一篇关于人工智能发展的文章内容..."
}
```

**响应体:**
```json
{
  "summary": "这是一篇关于人工智能技术发展现状和未来趋势的文章...",
  "tags": ["AI", "科技", "新闻"]
}
```

### GET /health

健康检查接口

**响应体:**
```json
{
  "status": "healthy",
  "service": "summarizer-classifier-service"
}
```

## 分类标签

系统支持以下分类标签：

- **科技**: AI、人工智能、机器学习、技术创新等
- **新闻**: 新闻报道、时事消息等
- **商业**: 企业、市场、经济、投资等
- **教育**: 学习、培训、研究、学术等
- **健康**: 医疗、保健、运动、营养等
- **娱乐**: 电影、音乐、游戏、体育等
- **生活**: 日常生活、文化、艺术、社会等
- **其他**: 未匹配到特定分类的内容

## 性能优化

- 使用轻量级 T5-small 模型，平衡性能和准确性
- 支持 GPU 加速（如果可用）
- 异步处理，提高并发性能
- 智能文本预处理和长度限制
- 备用摘要机制，确保服务稳定性

## 监控和日志

- 结构化日志记录
- 请求处理时间监控
- 错误处理和异常捕获
- Docker 健康检查

## 开发说明

### 环境要求

- Python 3.9+
- 内存: 建议 2GB+
- 存储: 模型文件约 500MB

### 模型下载

首次运行时，系统会自动下载 T5-small 模型文件。如果网络受限，可以预先下载：

```python
from transformers import pipeline
summarizer = pipeline("summarization", model="t5-small")
```

### 自定义配置

可以通过修改 `app/nlp.py` 中的配置来调整：

- 摘要长度限制
- 分类关键词
- 模型参数

## 故障排除

### 常见问题

1. **模型加载失败**
   - 检查网络连接
   - 确保有足够的存储空间
   - 查看日志获取详细错误信息

2. **内存不足**
   - 增加容器内存限制
   - 使用更小的模型
   - 减少并发请求数

3. **处理速度慢**
   - 启用 GPU 支持
   - 调整文本长度限制
   - 优化模型参数

### 日志查看

```bash
# Docker 容器日志
docker logs summarizer-classifier-service

# 实时日志
docker logs -f summarizer-classifier-service
```

## 贡献指南

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建 Pull Request

## 许可证

MIT License