import puppeteer from 'puppeteer';
import { savePage } from './db';
import { logger } from './logger';

// 爬取结果接口
export interface CrawlResult {
  url: string;
  title: string;
  content: string;
  html: string;
  source: string;
  timestamp: string;
}

// 验证 URL 格式
function isValidUrl(url: string): boolean {
  try {
    new URL(url);
    return true;
  } catch {
    return false;
  }
}

// 爬取页面函数
export async function crawlPageSimple(url: string): Promise<CrawlResult> {
  logger.info(`Starting to crawl: ${url}`);
  
  // 验证 URL
  if (!isValidUrl(url)) {
    const error = 'Invalid URL format';
    logger.error(`Crawl failed for ${url}: ${error}`);
    throw new Error(error);
  }

  let browser;
  let page;
  
  try {
    // 启动浏览器
    browser = await puppeteer.launch({
      headless: true,
      args: [
        '--no-sandbox',
        '--disable-setuid-sandbox',
        '--disable-dev-shm-usage',
        '--disable-gpu',
        '--disable-web-security'
      ]
    });
    
    page = await browser.newPage();
    
    // 设置用户代理
    await page.setUserAgent('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36');
    
    // 导航到页面
    await page.goto(url, { waitUntil: 'networkidle2', timeout: 30000 });
    
    // 等待页面加载
    await new Promise(resolve => setTimeout(resolve, 2000));
    
    // 提取标题
    const title = await page.evaluate(() => {
      return document.title || 'No title';
    });
    
    // 提取段落内容
    const paragraphs = await page.evaluate(() => {
      const pElements = Array.from(document.querySelectorAll('p'));
      return pElements.map(p => p.textContent?.trim()).filter(text => text && text.length > 0);
    });
    
    const content = paragraphs.join('\n\n');
    
    const result: CrawlResult = {
      url,
      title,
      content: content || 'No content found',
      source: 'crawlee',
      timestamp: new Date().toISOString()
    };
    
    logger.info(`Successfully crawled ${url}: title="${title}", content length=${content.length}`);
    
    // 保存到数据库
    try {
      await savePage({
        url: result.url,
        title: result.title,
        content: result.content,
        source: 'puppeteer',
        timestamp: new Date()
      });
      logger.info(`Saved page data to database for ${url}`);
    } catch (dbError) {
      logger.warn(`Failed to save to database: ${dbError}`);
      // 不影响爬取结果
    }
    
    return result;
    
  } catch (error) {
    const errorMessage = error instanceof Error ? error.message : String(error);
    logger.error(`Crawl failed for ${url}: ${errorMessage}`);
    
    throw new Error(errorMessage);
  } finally {
    // 清理资源
    try {
      if (page) await page.close();
      if (browser) await browser.close();
    } catch (cleanupError) {
      logger.warn(`Cleanup error: ${cleanupError}`);
    }
  }
}