你是一个资深 DevOps 工程师，请帮我更新 JCrawlersystem 项目的 docker-compose.yaml 文件，要求如下：

## 服务列表
1. postgres
   - 使用 postgres:15 镜像
   - 用户：admin
   - 密码：secret
   - 数据库：crawler_db
   - 端口映射：5432:5432

2. colly-service
   - build 路径: ./colly-service
   - 暴露端口: 8001:8000
   - 环境变量:
     DATABASE_URL=postgres://admin:secret@postgres:5432/crawler_db
   - 依赖 postgres

3. scrapy-service
   - build 路径: ./scrapy-service
   - 暴露端口: 8002:8000
   - 环境变量:
     DATABASE_URL=postgres://admin:secret@postgres:5432/crawler_db
   - 依赖 postgres

4. crawlee-service
   - build 路径: ./crawlee-service
   - 暴露端口: 8003:8000
   - 环境变量:
     DATABASE_URL=postgres://admin:secret@postgres:5432/crawler_db
   - 依赖 postgres

5. playwright-service
   - build 路径: ./playwright-service
   - 暴露端口: 8004:8000
   - 环境变量:
     DATABASE_URL=postgres://admin:secret@postgres:5432/crawler_db
   - 依赖 postgres

6. orchestrator-service (新增)
   - build 路径: ./orchestrator-service
   - 暴露端口: 8000:8000 （作为统一入口）
   - 环境变量：
     COLLY_URL=http://colly-service:8000
     SCRAPY_URL=http://scrapy-service:8000
     CRAWLEE_URL=http://crawlee-service:8000
     PLAYWRIGHT_URL=http://playwright-service:8000
   - depends_on: colly-service, scrapy-service, crawlee-service, playwright-service

## 其他要求
- 所有服务都放在同一个自定义网络（默认 bridge 也可以），确保 orchestrator 能通过服务名访问下游。
- 输出完整的 docker-compose.yaml，不要省略。
- 保证执行 `docker-compose up --build` 后，可以一键启动 postgres、四个微服务、以及 orchestrator-service。
