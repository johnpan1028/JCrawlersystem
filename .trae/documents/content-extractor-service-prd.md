# Content Extractor Service 产品需求文档

## 1. Product Overview

Content Extractor Service 是一个专门用于从网页 HTML 中提取结构化内容的微服务。该服务能够智能识别并提取网页的标题、正文内容和主要图片，为爬虫系统提供高质量的内容清洗能力。

该服务解决了原始 HTML 内容冗余、格式混乱的问题，为下游数据处理和分析提供干净、结构化的内容数据。

## 2. Core Features

### 2.1 User Roles

本服务为 API 服务，无需用户注册，主要服务对象为其他微服务和开发者。

### 2.2 Feature Module

我们的内容提取服务包含以下核心页面：
1. **API 接口页面**：提供 POST /clean 接口，接收 URL 和原始 HTML，返回提取的结构化内容。

### 2.3 Page Details

| Page Name | Module Name | Feature description |
|-----------|-------------|---------------------|
| API 接口 | 内容提取接口 | 接收包含 url 和 raw_html 的 JSON 请求，使用 Newspaper3k 提取标题、正文和主图，返回结构化的 JSON 响应 |
| API 接口 | 健康检查接口 | 提供服务状态检查，确保服务正常运行 |
| API 接口 | 错误处理 | 处理无效输入、提取失败等异常情况，返回标准化错误响应 |

## 3. Core Process

**主要操作流程：**
1. 客户端发送 POST 请求到 /clean 接口，包含目标 URL 和原始 HTML 内容
2. 服务接收请求，验证输入参数的有效性
3. 使用 Newspaper3k 库解析 HTML，提取标题、正文内容和主要图片
4. 将提取结果封装为标准 JSON 格式返回给客户端
5. 如果提取失败，返回错误信息和状态码

```mermaid
graph TD
  A[客户端请求] --> B[POST /clean 接口]
  B --> C[参数验证]
  C --> D[Newspaper3k 内容提取]
  D --> E[返回结构化数据]
  C --> F[参数错误]
  D --> G[提取失败]
  F --> H[错误响应]
  G --> H[错误响应]
```

## 4. User Interface Design

### 4.1 Design Style

作为 API 服务，本服务主要通过 FastAPI 自动生成的 Swagger UI 提供接口文档：
- 主色调：FastAPI 默认的蓝色主题 (#1f2937, #3b82f6)
- 按钮样式：圆角按钮，现代化设计
- 字体：系统默认字体，14px 标准大小
- 布局风格：简洁的 API 文档布局
- 图标风格：使用 FastAPI 标准图标

### 4.2 Page Design Overview

| Page Name | Module Name | UI Elements |
|-----------|-------------|-------------|
| Swagger UI | API 文档页面 | 标准 FastAPI 文档界面，包含接口列表、参数说明、示例请求和响应 |
| Swagger UI | 接口测试 | 交互式接口测试功能，支持直接在浏览器中测试 API |

### 4.3 Responsiveness

Swagger UI 默认支持响应式设计，适配桌面和移动设备访问。