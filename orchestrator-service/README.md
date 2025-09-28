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

### POST /orchestrate

智能编排爬取任务，支持任务状态跟踪。

**请求参数:**
```json
{
  "url": "https://example.com"
}
```

**响应格式:**
```json
{
  "task_id": "abc123-def456-ghi789",
  "url": "https://example.com",
  "title": "页面标题",
  "content": "页面内容",
  "source": "colly",
  "timestamp": "2025-01-26T12:34:56Z"
}
```

### GET /status/{task_id}

查询任务执行状态和进度。

**响应格式:**
```json
{
  "task_id": "abc123-def456-ghi789",
  "url": "https://example.com",
  "task_type": "web_crawl",
  "status": "running",
  "current_step": "crawl",
  "progress": 75,
  "total_steps": 5,
  "completed_steps": 3,
  "created_at": "2025-01-26T12:34:56Z",
  "started_at": "2025-01-26T12:35:00Z",
  "updated_at": "2025-01-26T12:35:30Z",
  "last_heartbeat": "2025-01-26T12:35:30Z",
  "heartbeat_interval": 30,
  "is_timeout": false,
  "error_message": null,
  "result_data": null
}
```

**任务状态说明:**
- `pending`: 任务已创建，等待执行
- `running`: 任务正在执行中
- `completed`: 任务执行完成
- `failed`: 任务执行失败
- `timeout`: 任务执行超时

**执行步骤说明:**
- `scout`: 侦察阶段，分析页面特征
- `crawl`: 爬取阶段，获取页面内容
- `extract`: 提取阶段，解析结构化数据
- `clean`: 清理阶段，数据清洗和格式化
- `export`: 导出阶段，生成最终结果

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

## 前端轮询使用方法

### 基本轮询流程

1. **提交任务**: 调用 `POST /orchestrate` 接口提交爬取任务
2. **获取任务ID**: 从响应中获取 `task_id`
3. **轮询状态**: 定期调用 `GET /status/{task_id}` 查询任务状态
4. **处理结果**: 根据任务状态更新UI或获取最终结果

### JavaScript 示例

```javascript
class TaskPoller {
  constructor(baseUrl = 'http://localhost:8000') {
    this.baseUrl = baseUrl;
    this.pollingInterval = 2000; // 2秒轮询一次
  }

  // 提交爬取任务
  async submitTask(url) {
    const response = await fetch(`${this.baseUrl}/orchestrate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url })
    });
    return await response.json();
  }

  // 查询任务状态
  async getTaskStatus(taskId) {
    const response = await fetch(`${this.baseUrl}/status/${taskId}`);
    return await response.json();
  }

  // 轮询任务直到完成
  async pollTask(taskId, onProgress = null) {
    return new Promise((resolve, reject) => {
      const poll = async () => {
        try {
          const status = await this.getTaskStatus(taskId);
          
          // 调用进度回调
          if (onProgress) {
            onProgress(status);
          }

          // 检查任务是否完成
          if (status.status === 'completed') {
            resolve(status);
          } else if (status.status === 'failed' || status.is_timeout) {
            reject(new Error(status.error_message || '任务执行失败'));
          } else {
            // 继续轮询
            setTimeout(poll, this.pollingInterval);
          }
        } catch (error) {
          reject(error);
        }
      };
      
      poll();
    });
  }

  // 完整的爬取流程
  async crawlWithProgress(url, onProgress = null) {
    // 1. 提交任务
    const task = await this.submitTask(url);
    
    // 2. 轮询直到完成
    const result = await this.pollTask(task.task_id, onProgress);
    
    return result;
  }
}

// 使用示例
const poller = new TaskPoller();

// 带进度回调的爬取
poller.crawlWithProgress('https://example.com', (status) => {
  console.log(`任务进度: ${status.progress}% - ${status.current_step}`);
  
  // 更新UI进度条
  updateProgressBar(status.progress);
  updateStatusText(`正在执行: ${status.current_step}`);
}).then(result => {
  console.log('爬取完成:', result);
  displayResult(result.result_data);
}).catch(error => {
  console.error('爬取失败:', error);
  showError(error.message);
});
```

### React Hook 示例

```javascript
import { useState, useEffect, useCallback } from 'react';

export function useTaskPoller(baseUrl = 'http://localhost:8000') {
  const [taskStatus, setTaskStatus] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const submitTask = useCallback(async (url) => {
    setIsLoading(true);
    setError(null);
    
    try {
      const response = await fetch(`${baseUrl}/orchestrate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url })
      });
      
      const task = await response.json();
      setTaskStatus(task);
      
      return task.task_id;
    } catch (err) {
      setError(err.message);
      setIsLoading(false);
      throw err;
    }
  }, [baseUrl]);

  const pollTaskStatus = useCallback(async (taskId) => {
    if (!taskId) return;

    try {
      const response = await fetch(`${baseUrl}/status/${taskId}`);
      const status = await response.json();
      
      setTaskStatus(status);

      if (status.status === 'completed') {
        setIsLoading(false);
      } else if (status.status === 'failed' || status.is_timeout) {
        setError(status.error_message || '任务执行失败');
        setIsLoading(false);
      }
      
      return status;
    } catch (err) {
      setError(err.message);
      setIsLoading(false);
      throw err;
    }
  }, [baseUrl]);

  // 自动轮询
  useEffect(() => {
    if (!taskStatus?.task_id || !isLoading) return;

    const interval = setInterval(() => {
      pollTaskStatus(taskStatus.task_id);
    }, 2000);

    return () => clearInterval(interval);
  }, [taskStatus?.task_id, isLoading, pollTaskStatus]);

  return {
    taskStatus,
    isLoading,
    error,
    submitTask,
    pollTaskStatus
  };
}

// 组件使用示例
function CrawlerComponent() {
  const { taskStatus, isLoading, error, submitTask } = useTaskPoller();

  const handleSubmit = async (url) => {
    try {
      await submitTask(url);
    } catch (err) {
      console.error('提交任务失败:', err);
    }
  };

  return (
    <div>
      {isLoading && (
        <div>
          <div>状态: {taskStatus?.status}</div>
          <div>步骤: {taskStatus?.current_step}</div>
          <div>进度: {taskStatus?.progress}%</div>
          <progress value={taskStatus?.progress} max="100" />
        </div>
      )}
      
      {error && <div className="error">错误: {error}</div>}
      
      {taskStatus?.status === 'completed' && (
        <div>任务完成! 结果: {JSON.stringify(taskStatus.result_data)}</div>
      )}
    </div>
  );
}
```

### 轮询最佳实践

1. **合理的轮询间隔**: 建议2-5秒，避免过于频繁的请求
2. **错误处理**: 处理网络错误、超时等异常情况
3. **用户体验**: 显示进度条和当前执行步骤
4. **资源清理**: 组件卸载时清理定时器
5. **重试机制**: 网络错误时实现指数退避重试
6. **缓存优化**: 避免重复请求相同的任务状态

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