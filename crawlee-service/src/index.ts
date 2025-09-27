import express, { Request, Response, NextFunction } from 'express';
import cors from 'cors';
import { initDB, closeDB, createTables } from './db';
import { crawlPageSimple, CrawlResult } from './simple-crawler';
import { CrawlError } from './crawler';
import { logger } from './logger';

// 禁用 Playwright 内存快照功能以避免 wmic.exe 错误
process.env.PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD = 'false';
process.env.PLAYWRIGHT_BROWSERS_PATH = '0';
process.env.DEBUG = 'pw:api';
process.env.PWDEBUG = '0';

// 创建 Express 应用
const app = express();

// 中间件配置
app.use(cors()); // 启用 CORS
app.use(express.json()); // 解析 JSON 请求体
app.use(express.urlencoded({ extended: true })); // 解析 URL 编码请求体

// 请求日志中间件
app.use((req: Request, res: Response, next: NextFunction) => {
  logger.info(`${req.method} ${req.path} - ${req.ip}`);
  next();
});

// 请求模型接口
interface CrawlRequest {
  url: string;
}

// 健康检查响应接口
interface HealthResponse {
  status: string;
}

// POST /crawl - 爬取网页接口
app.post('/crawl', async (req: Request, res: Response): Promise<void> => {
  try {
    const { url }: CrawlRequest = req.body;
    
    // 验证请求参数
    if (!url) {
      res.status(400).json({
        error: 'URL is required'
      } as CrawlError);
      return;
    }
    
    // 验证URL格式
    if (!url.startsWith('http://') && !url.startsWith('https://')) {
      res.status(400).json({
        error: 'URL must start with http:// or https://'
      } as CrawlError);
      return;
    }
    
    logger.info(`Received crawl request for: ${url}`);
    
    // 爬取页面
    const result = await crawlPageSimple(url);
    
    if (!result) {
      res.status(500).json({
        error: 'Failed to crawl page: no content found'
      } as CrawlError);
      return;
    }
    
    // 返回成功响应
    res.json(result);
    
  } catch (error) {
    logger.error(`Crawl error: ${error}`);
    
    // 返回错误响应
    res.status(500).json({
      error: `Failed to crawl page: ${error instanceof Error ? error.message : String(error)}`
    } as CrawlError);
  }
});

// GET /health - 健康检查接口
app.get('/health', (req: Request, res: Response) => {
  res.json({
    status: 'ok'
  } as HealthResponse);
});

// GET / - 根路径，返回服务信息
app.get('/', (req: Request, res: Response) => {
  res.json({
    service: 'Crawlee Web Crawler Service',
    version: '1.0.0',
    description: 'A web crawler microservice based on Crawlee and Express',
    endpoints: {
      'POST /crawl': 'Crawl a web page',
      'GET /health': 'Health check',
      'GET /': 'Service information'
    },
    timestamp: new Date().toISOString()
  });
});

// 404 处理
app.use('*', (req: Request, res: Response) => {
  res.status(404).json({
    error: `Route ${req.method} ${req.originalUrl} not found`
  });
});

// 全局错误处理中间件
app.use((error: Error, req: Request, res: Response, next: NextFunction) => {
  logger.error(`Unhandled error: ${error.message}`);
  
  res.status(500).json({
    error: 'Internal server error'
  } as CrawlError);
});

// 获取端口号
const port = process.env.PORT || 8000;

// 应用启动函数
async function startServer() {
  try {
    // 初始化数据库
    logger.info('Initializing database...');
    await initDB();
    await createTables();
    logger.info('Database initialized successfully');
    
    // 启动服务器
    const server = app.listen(port, () => {
      logger.info(`Crawlee service started on port ${port}`);
      logger.info(`Health check: http://localhost:${port}/health`);
      logger.info(`Crawl endpoint: http://localhost:${port}/crawl`);
    });
    
    // 优雅关闭处理
    const gracefulShutdown = async (signal: string) => {
      logger.info(`Received ${signal}, shutting down gracefully...`);
      
      server.close(async () => {
        logger.info('HTTP server closed');
        
        try {
          await closeDB();
          logger.info('Database connection closed');
        } catch (error) {
          logger.error(`Error closing database: ${error}`);
        }
        
        process.exit(0);
      });
      
      // 强制退出（如果优雅关闭超时）
      setTimeout(() => {
        logger.error('Forced shutdown due to timeout');
        process.exit(1);
      }, 10000);
    };
    
    // 监听关闭信号
    process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
    process.on('SIGINT', () => gracefulShutdown('SIGINT'));
    
  } catch (error) {
    logger.error(`Failed to start server: ${error}`);
    process.exit(1);
  }
}

// 启动服务器
if (require.main === module) {
  startServer();
}

export default app;