# JCrawlersystem 测试方案

## 概述

本测试方案为 JCrawlersystem 分布式爬虫系统提供全面的测试覆盖，包括健康检查、功能测试、集成测试、数据库测试和性能测试。

## 系统架构

JCrawlersystem 包含以下组件：

### 核心服务
- **Orchestrator Service** (端口 9000) - 主编排服务
- **PostgreSQL Database** - 数据存储

### 爬虫服务
- **Colly Service** (端口 9010) - Go语言轻量级爬虫
- **Scrapy Service** (端口 9011) - Python Scrapy框架
- **Crawlee Service** (端口 9012) - Node.js爬虫框架
- **Playwright Service** (端口 9013) - 浏览器自动化

### 数据处理服务
- **Content Extractor Service** (端口 9001) - 内容提取
- **Noise Filter Service** (端口 9002) - 噪声过滤
- **Dedup Service** (端口 9003) - 去重处理
- **Field Extractor Service** (端口 9004) - 字段提取
- **Summarizer Classifier Service** (端口 9005) - 摘要分类

## 测试文件说明

### 1. test_health.py - 健康检查测试

**目的**: 验证所有微服务的健康状态和可用性

**测试内容**:
- 10个微服务的健康检查接口
- 服务响应时间监控
- 服务状态验证
- 连接超时处理

**运行方式**:
```bash
# 运行所有健康检查测试
pytest test_health.py -v

# 运行特定服务的健康检查
pytest test_health.py::TestHealthCheck::test_orchestrator_health -v

# 并行运行健康检查
pytest test_health.py -n auto
```

### 2. test_services.py - 微服务功能测试

**目的**: 测试各微服务的核心功能接口

**测试内容**:
- 爬虫服务的抓取功能
- 内容处理服务的处理能力
- 错误处理和异常情况
- 响应格式验证

**运行方式**:
```bash
# 运行所有功能测试
pytest test_services.py -v

# 运行爬虫服务测试
pytest test_services.py -k "crawler" -v

# 运行内容处理测试
pytest test_services.py -k "content" -v
```

### 3. test_database.py - 数据库一致性测试

**目的**: 验证数据库连接、表结构和数据一致性

**测试内容**:
- 数据库连接测试
- 表结构验证
- 数据约束检查
- 关系完整性验证
- 性能基准测试

**运行方式**:
```bash
# 运行数据库测试
pytest test_database.py -v

# 运行连接测试
pytest test_database.py::TestDatabaseConnection -v

# 运行性能测试
pytest test_database.py::TestDatabasePerformance -v
```

### 4. test_integration.py - 端到端集成测试

**目的**: 测试完整的数据流和服务协调

**测试内容**:
- Orchestrator 完整工作流
- 服务选择逻辑验证
- 端到端数据处理
- 错误恢复机制
- 并发请求处理

**运行方式**:
```bash
# 运行集成测试
pytest test_integration.py -v

# 运行端到端测试
pytest test_integration.py::TestOrchestratorIntegration::test_end_to_end_crawl_flow -v

# 运行并发测试
pytest test_integration.py::TestOrchestratorIntegration::test_concurrent_requests -v
```

### 5. locustfile.py - 并发压力测试

**目的**: 测试系统在高并发情况下的性能表现

**测试内容**:
- 并发用户模拟
- 响应时间监控
- 错误率统计
- 系统负载测试

**运行方式**:
```bash
# Web界面模式（推荐）
locust -f locustfile.py --host=http://localhost:9000
# 然后访问 http://localhost:8089

# 命令行模式
locust -f locustfile.py --host=http://localhost:9000 --users=10 --spawn-rate=2 --run-time=60s --headless

# 生成HTML报告
locust -f locustfile.py --host=http://localhost:9000 --users=10 --spawn-rate=2 --run-time=60s --headless --html=load_test_report.html
```

## 环境准备

### 1. 安装依赖

```bash
# 进入测试目录
cd tests/

# 安装测试依赖
pip install -r requirements.txt
```

### 2. 环境变量配置

创建 `.env` 文件或设置环境变量：

```bash
# 服务URL配置
export ORCHESTRATOR_URL="http://localhost:9000"
export COLLY_URL="http://localhost:9010"
export SCRAPY_URL="http://localhost:9011"
export CRAWLEE_URL="http://localhost:9012"
export PLAYWRIGHT_URL="http://localhost:9013"
export CONTENT_EXTRACTOR_URL="http://localhost:9001"
export NOISE_FILTER_URL="http://localhost:9002"
export DEDUP_URL="http://localhost:9003"
export FIELD_EXTRACTOR_URL="http://localhost:9004"
export SUMMARIZER_CLASSIFIER_URL="http://localhost:9005"

# 数据库配置
export DATABASE_URL="postgresql://username:password@localhost:5432/jcrawler"

# 测试配置
export TESTING=1
```

### 3. 启动服务

确保所有微服务都已启动并运行在指定端口上。

## 测试执行

### 快速测试

```bash
# 运行所有测试
pytest -v

# 运行冒烟测试
pytest -m smoke -v

# 运行关键测试
pytest -m critical -v
```

### 分类测试

```bash
# 健康检查测试
pytest -m health -v

# 集成测试
pytest -m integration -v

# 数据库测试
pytest -m database -v

# API测试
pytest -m api -v
```

### 并行测试

```bash
# 自动检测CPU核心数并行运行
pytest -n auto

# 指定并行进程数
pytest -n 4
```

### 生成测试报告

```bash
# 生成HTML报告
pytest --html=reports/test_report.html --self-contained-html

# 生成覆盖率报告
pytest --cov=. --cov-report=html:reports/coverage

# 生成JUnit XML报告
pytest --junit-xml=reports/junit.xml
```

## 性能测试

### Locust 负载测试

1. **启动Web界面**:
   ```bash
   locust -f locustfile.py --host=http://localhost:9000
   ```
   访问 http://localhost:8089 配置测试参数

2. **命令行测试**:
   ```bash
   # 轻量级测试
   locust -f locustfile.py --host=http://localhost:9000 --users=5 --spawn-rate=1 --run-time=30s --headless
   
   # 中等负载测试
   locust -f locustfile.py --host=http://localhost:9000 --users=20 --spawn-rate=2 --run-time=120s --headless
   
   # 高负载测试
   locust -f locustfile.py --host=http://localhost:9000 --users=50 --spawn-rate=5 --run-time=300s --headless
   ```

3. **微服务专项测试**:
   ```bash
   # 测试特定微服务
   locust -f locustfile.py MicroserviceUser --host=http://localhost:9001 --users=10 --spawn-rate=2 --run-time=60s --headless
   ```

## 测试数据管理

### 测试数据清理

测试会自动清理生成的测试数据，包括：
- 测试URL的爬取记录
- 临时数据库记录
- 缓存文件

### 测试隔离

- 每个测试用例使用独立的数据
- 数据库事务回滚确保测试隔离
- 模拟外部服务避免依赖

## 故障排除

### 常见问题

1. **服务连接失败**
   - 检查服务是否启动
   - 验证端口配置
   - 检查防火墙设置

2. **数据库连接错误**
   - 验证数据库URL
   - 检查数据库服务状态
   - 确认用户权限

3. **测试超时**
   - 增加超时时间配置
   - 检查网络延迟
   - 优化测试用例

4. **依赖包冲突**
   - 使用虚拟环境
   - 更新依赖版本
   - 检查包兼容性

### 调试技巧

```bash
# 详细输出模式
pytest -v -s

# 显示局部变量
pytest --tb=long

# 进入调试模式
pytest --pdb

# 只运行失败的测试
pytest --lf

# 运行到第一个失败就停止
pytest -x
```

## 持续集成

### GitHub Actions 示例

```yaml
name: JCrawler Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:13
        env:
          POSTGRES_PASSWORD: test
          POSTGRES_DB: jcrawler_test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        cd tests
        pip install -r requirements.txt
    
    - name: Run tests
      run: |
        cd tests
        pytest -v --cov=. --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./tests/coverage.xml
```

## 测试指标

### 覆盖率目标
- 代码覆盖率: ≥ 80%
- 分支覆盖率: ≥ 70%
- 功能覆盖率: ≥ 90%

### 性能指标
- 健康检查响应时间: < 1秒
- API响应时间: < 5秒
- 数据库查询时间: < 2秒
- 并发处理能力: ≥ 10 RPS

### 可靠性指标
- 服务可用性: ≥ 99%
- 错误率: < 1%
- 恢复时间: < 30秒

## 贡献指南

### 添加新测试

1. 在相应的测试文件中添加测试方法
2. 使用适当的pytest标记
3. 添加详细的文档字符串
4. 确保测试隔离和清理

### 测试命名规范

- 测试文件: `test_*.py`
- 测试类: `Test*`
- 测试方法: `test_*`
- 使用描述性名称

### 代码质量

```bash
# 代码格式化
black .

# 导入排序
isort .

# 代码检查
flake8 .

# 类型检查
mypy .
```

## 联系方式

如有问题或建议，请联系开发团队或提交Issue。

---

**最后更新**: 2024年1月
**版本**: 1.0.0
**维护者**: JCrawler开发团队
