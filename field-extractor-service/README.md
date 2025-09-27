# Field Extractor Service

字段提取微服务，从清理后的文本中提取结构化字段。

## 功能特性

- 使用正则表达式和 spaCy NLP 模型提取字段
- 支持提取作者、发布时间、价格、评论数等字段
- 提供 RESTful API 接口
- 支持中英文文本处理

## 技术栈

- **框架**: FastAPI + uvicorn
- **NLP**: spaCy
- **文本处理**: regex
- **容器化**: Docker

## API 接口

### POST /extract

提取文本中的结构化字段。

**请求体**:
```json
{
  "url": "https://example.com/article",
  "clean_text": "作者：张三 发布时间：2025-01-15 价格：￥199.00 评论：25条评论"
}
```

**响应**:
```json
{
  "fields": {
    "author": "张三",
    "publish_time": "2025-01-15",
    "price": "199.00",
    "comment_count": "25"
  }
}
```

### GET /health

健康检查接口。

**响应**:
```json
{
  "status": "healthy",
  "service": "field-extractor-service"
}
```

## 支持的字段类型

1. **作者 (author)**
   - 作者：张三
   - by John Doe
   - 发布者：用户名

2. **发布时间 (publish_time)**
   - 2025-01-15
   - 2025年1月15日
   - 01/15/2025

3. **价格 (price)**
   - ￥199.00
   - $29.99
   - 价格：199元

4. **评论数 (comment_count)**
   - 25条评论
   - 评论：100
   - 50 comments

## 本地开发

### 安装依赖

```bash
pip install -r requirements.txt
```

### 下载 spaCy 模型

```bash
# 英文模型
python -m spacy download en_core_web_sm

# 中文模型（可选）
python -m spacy download zh_core_web_sm
```

### 启动服务

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

服务将在 http://localhost:8000 启动。

### API 文档

启动服务后，访问 http://localhost:8000/docs 查看 Swagger API 文档。

## Docker 部署

### 构建镜像

```bash
docker build -t field-extractor-service .
```

### 运行容器

```bash
docker run -p 8000:8000 field-extractor-service
```

## 测试示例

```bash
curl -X POST "http://localhost:8000/extract" \
     -H "Content-Type: application/json" \
     -d '{
       "url": "https://example.com",
       "clean_text": "作者：李四 发布时间：2025-01-15 价格：￥299.00 评论：50条评论"
     }'
```

## 注意事项

1. 如果 spaCy 模型下载失败，服务将仅使用正则表达式进行字段提取
2. 支持中英文混合文本处理
3. 提取结果可能因文本格式而异，建议根据实际需求调整正则表达式模式
4. 服务默认监听 8000 端口

## 错误处理

- 400: 请求参数错误（如 clean_text 为空）
- 500: 服务内部错误

所有错误都会返回详细的错误信息以便调试。