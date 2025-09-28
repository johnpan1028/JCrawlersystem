import { PuppeteerCrawler } from 'crawlee';
import { saveRawPage } from './db';
import { logger } from './logger';

// 爬取结果接口
export interface CrawlResult {
  url: string;
  title: string;
  content: string;
  html: string;
  source: string;
  timestamp: Date;
}

// 爬取错误接口
export interface CrawlError {
  error: string;
}

/**
 * 验证URL格式
 */
function validateURL(url: string): boolean {
  try {
    const urlObj = new URL(url);
    return urlObj.protocol === 'http:' || urlObj.protocol === 'https:';
  } catch {
    return false;
  }
}

/**
 * 使用 Crawlee PlaywrightCrawler 爬取网页
 */
export async function crawlPage(url: string): Promise<CrawlResult | null> {
  // 验证URL
  if (!validateURL(url)) {
    throw new Error('Invalid URL format');
  }
  
  logger.info(`Starting to crawl: ${url}`);
  
  let result: CrawlResult | null = null;
  
  // 创建 PuppeteerCrawler 实例
  const crawler = new PuppeteerCrawler({
    // 请求处理器
    requestHandler: async ({ request, page, log }) => {
      log.info(`Processing ${request.loadedUrl}`);
      
      try {
        // 等待页面加载完成
        await new Promise(resolve => setTimeout(resolve, 2000));
        
        // 提取标题
        const title = await page.title() || '';
        
        // 提取所有 p 标签的文本内容
        const paragraphs = await page.$$eval('p', (elements) => {
          return elements
            .map(el => el.textContent?.trim())
            .filter(text => text && text.length > 0)
            .join(' ');
        });
        
        const content = paragraphs || '';
        
        // 获取完整的HTML内容
        const html = await page.content();
        
        // 创建结果对象
        const crawlResult: CrawlResult = {
          url: request.loadedUrl || request.url,
          title,
          content,
          html,
          source: 'crawlee',
          timestamp: new Date()
        };
        
        // 保存到数据库
        await saveRawPage({
          url: crawlResult.url,
          title: crawlResult.title,
          content_raw: crawlResult.html,
          source: crawlResult.source,
          fetched_at: crawlResult.timestamp
        });
        
        result = crawlResult;
        
        log.info(`Successfully crawled: ${request.loadedUrl}`);
        
      } catch (error) {
        log.error(`Error processing ${request.loadedUrl}: ${error}`);
        throw error;
      }
    },
    
    // 失败请求处理器
    failedRequestHandler: async ({ request, log }) => {
      log.error(`Request ${request.url} failed too many times`);
    },
    
    // 爬虫配置
    maxRequestsPerCrawl: 1, // 只爬取一个页面
    requestHandlerTimeoutSecs: 30, // 30秒超时
    
    // Puppeteer 配置
    launchContext: {
      launchOptions: {
        headless: true, // 无头模式
        timeout: 30000, // 30秒启动超时
        args: [
          '--no-sandbox',
          '--disable-setuid-sandbox',
          '--disable-dev-shm-usage',
          '--disable-gpu',
          '--disable-web-security',
          '--disable-features=VizDisplayCompositor'
        ],
      },
    },
    
    // 重试配置
    maxRequestRetries: 2,
    
    // 并发配置
    maxConcurrency: 1,
  });
  
  try {
    // 开始爬取
    await crawler.run([url]);
    
    if (!result) {
      throw new Error('No content extracted from the page');
    }
    
    logger.info(`Crawl completed successfully for: ${url}`);
    return result;
    
  } catch (error) {
    logger.error(`Crawl failed for ${url}: ${error}`);
    throw error;
  } finally {
    // 清理资源
    await crawler.teardown();
  }
}

/**
 * 批量爬取多个URL（可选功能）
 */
export async function crawlMultiplePages(urls: string[]): Promise<CrawlResult[]> {
  const results: CrawlResult[] = [];
  
  for (const url of urls) {
    try {
      const result = await crawlPage(url);
      if (result) {
        results.push(result);
      }
    } catch (error) {
      logger.error(`Failed to crawl ${url}: ${error}`);
      // 继续处理其他URL
    }
  }
  
  return results;
}

/**
 * 获取爬虫统计信息
 */
export function getCrawlerStats() {
  return {
    service: 'crawlee',
    version: '1.0.0',
    engine: 'playwright',
    timestamp: new Date().toISOString()
  };
}