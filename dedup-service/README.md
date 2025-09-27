# Dedup Service

基于 SimHash 算法的内容去重微服务，用于检测和识别重复的文本内容。

## 功能特性

- 🔍 **智能去重**: 使用 SimHash 算法计算文本指纹，快速检测相似内容
- 📊 **相似度评分**: 提供精确的相似度分数 (0.0-1.0)
- 🗄️ **数据持久化**: 使用 PostgreSQL 存储内容指纹和元数据
- 🚀 **高性能**: 基于 FastAPI 构建，支持异步处理
- 🐳 **容器化**: 提供 Docker 支持，易于部署
- 📝 **完整文档**: 自动生成的 API 文档

## 技术栈

- **Web 框架**: FastAPI + Uvicorn
- **去重算法**: SimHash
- **数据库**: PostgreSQL
- **容器化**: Docker
- **Python 版本**: 3.11+

## 项目结构

```
dedup-service/
├── app/
│   ├── __init__.py          # Python 包初始化
│   ├── main.py              # FastAPI 主应用
│   ├── database.py          # 数据库连接和模型
│   └── dedup.py             # SimHash 去重逻辑
├── requirements.txt         # Python 依赖
├── Dockerfile              # Docker 构建文件
└── README.md               # 项目文档
```

## 快速开始

### 环境要求

- Python 3.11+
- PostgreSQL 12+
- Docker (可选)

### 本地开发

1. **克隆项目**
   ```bash
   git clone <repository-url>
   cd dedup-service
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **配置环境变量**
   ```bash
   export DATABASE_URL="postgresql://username:password@localhost:5432/dedup_db"
   ```

4. **启动服务**
   ```bash
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

5. **访问文档**
   - API 文档: http://localhost:8000/docs
   - ReDoc 文档: http://localhost:8000/redoc

### Docker 部署

1. **构建镜像**
   ```bash
   docker build -t dedup-service .
   ```

2. **运行容器**
   ```bash
   docker run -d \
     --name dedup-service \
     -p 8000:8000 \
     -e DATABASE_URL="postgresql://username:password@host:5432/dedup_db" \
     dedup-service
   ```

### Docker Compose 部署

创建 `docker-compose.yml` 文件：

```yaml
version: '3.8'

services:
  dedup-service:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@postgres:5432/dedup_db
    depends_on:
      - postgres
    restart: unless-stopped

  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=dedup_db
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    restart: unless-stopped

volumes:
  postgres_data:
```

启动服务：
```bash
docker-compose up -d
```

## API 接口

### POST /dedup

检查内容是否重复

**请求体:**
```json
{
  "url": "https://example.com/article/123",
  "clean_text": "这是一篇关于人工智能的文章内容..."
}
```

**响应体:**
```json
{
  "is_duplicate": true,
  "similarity_score": 0.92,
  "existing_id": 123,
  "existing_url": "https://example.com/article/456",
  "new_id": null,
  "hamming_distance": 2
}
```

### GET /health

健康检查接口

**响应体:**
```json
{
  "status": "healthy",
  "service": "dedup-service",
  "version": "1.0.0",
  "database_connected": true
}
```

### GET /content/{content_id}

根据 ID 获取内容信息

**响应体:**
```json
{
  "id": 123,
  "url": "https://example.com/article/123",
  "simhash_value": 1234567890123456789,
  "created_at": "2024-01-01T12:00:00",
  "text_length": 1500,
  "text_preview": "这是一篇关于人工智能的文章内容..."
}
```

## 配置说明

### 环境变量

| 变量名 | 必需 | 默认值 | 说明 |
|--------|------|--------|------|
| `DATABASE_URL` | 是 | - | PostgreSQL 连接字符串 |
| `HOST` | 否 | `0.0.0.0` | 服务监听地址 |
| `PORT` | 否 | `8000` | 服务监听端口 |

### 相似度阈值

默认汉明距离阈值为 3，表示两个 SimHash 值的汉明距离小于等于 3 时认为内容相似。

- 阈值越小，相似度要求越高
- 阈值范围: 0-64
- 推荐值: 3-5

## 算法原理

### SimHash 算法

SimHash 是一种局部敏感哈希算法，特别适用于文本去重：

1. **特征提取**: 将文本分词并提取特征
2. **权重计算**: 为每个特征分配权重
3. **指纹生成**: 生成固定长度的二进制指纹
4. **相似度计算**: 通过汉明距离计算相似度

### 相似度计算

```
相似度分数 = 1 - (汉明距离 / 64)
```

例如：
- 汉明距离 = 0，相似度 = 1.0 (完全相同)
- 汉明距离 = 3，相似度 = 0.953 (高度相似)
- 汉明距离 = 10，相似度 = 0.844 (中等相似)

## 性能优化

### 数据库索引

- `simhash_value`: 用于快速查找相似内容
- `url`: 用于避免重复插入
- `created_at`: 用于时间范围查询

### 批量处理

对于大量内容的去重，建议：

1. 使用批量插入减少数据库连接开销
2. 实现异步处理提高并发性能
3. 考虑使用缓存减少数据库查询

## 监控和日志

### 日志级别

- `INFO`: 正常操作日志
- `ERROR`: 错误和异常日志
- `DEBUG`: 详细调试信息

### 健康检查

服务提供 `/health` 接口用于监控：

- 服务状态
- 数据库连接状态
- 版本信息

## 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查 `DATABASE_URL` 环境变量
   - 确认 PostgreSQL 服务正在运行
   - 验证数据库用户权限

2. **内存使用过高**
   - 检查文本长度是否过大
   - 考虑实现文本截断
   - 监控数据库连接池

3. **响应时间过长**
   - 检查数据库索引
   - 优化 SimHash 计算
   - 考虑使用缓存

### 调试模式

启用调试模式：
```bash
export LOG_LEVEL=DEBUG
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --log-level debug
```

## 贡献指南

1. Fork 项目
2. 创建功能分支
3. 提交更改
4. 推送到分支
5. 创建 Pull Request

## 许可证

MIT License

## 更新日志

### v1.0.0
- 初始版本发布
- 基础去重功能
- FastAPI 接口
- Docker 支持