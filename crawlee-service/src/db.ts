import { Pool, PoolClient } from 'pg';
import { logger } from './logger';

// 数据库连接池
let pool: Pool | null = null;

// 原始页面数据接口
export interface RawPage {
  id?: number;
  url: string;
  title: string;
  content_raw: string;
  source: string;
  fetched_at: Date;
  simhash?: string;
  page_metadata?: string;
  status?: string;
  created_at?: Date;
}

/**
 * 初始化数据库连接池
 */
export async function initDB(): Promise<void> {
  let databaseUrl = process.env.DATABASE_URL || 'postgresql://admin:secret@postgres:5432/crawler_db?sslmode=disable';
  
  // Node.js的pg驱动不支持postgresql+psycopg2前缀，需要转换
  if (databaseUrl.startsWith('postgresql+psycopg2')) {
    databaseUrl = databaseUrl.replace('postgresql+psycopg2', 'postgresql');
  }
  
  try {
    const needsSslDisable = databaseUrl.includes('sslmode=disable') || databaseUrl.includes('ssl=false');
    const sanitizedUrl = databaseUrl.replace(/\?sslmode=disable/, '').replace(/\?ssl=false/, '');
    pool = new Pool({
      connectionString: sanitizedUrl,
      ssl: needsSslDisable ? false : undefined,
      min: 1,
      max: 10,
      idleTimeoutMillis: 30000,
      connectionTimeoutMillis: 2000,
    });
    
    // 测试连接
    const client = await pool.connect();
    await client.query('SELECT NOW()');
    client.release();
    
    logger.info('Database connection pool created successfully');
  } catch (error) {
    logger.warn(`Failed to create database connection pool: ${error}`);
    pool = null;
  }
}

/**
 * 关闭数据库连接池
 */
export async function closeDB(): Promise<void> {
  if (pool) {
    await pool.end();
    pool = null;
    logger.info('Database connection pool closed');
  }
}

/**
 * 创建数据库表
 */
export async function createTables(): Promise<void> {
  if (!pool) {
    logger.warn('Database not connected, skipping table creation');
    return;
  }
  
  // 使用统一的raw_pages表结构，定义在database/models.py中
  logger.info('Using existing raw_pages table structure defined in database/models.py');
}

/**
 * 保存原始页面数据到数据库
 */
export async function saveRawPage(pageData: Omit<RawPage, 'id' | 'created_at'>): Promise<boolean> {
  if (!pool) {
    logger.warn('Database not connected, skipping save');
    return false;
  }
  
  const query = `
    INSERT INTO raw_pages (url, title, content_raw, source, fetched_at, simhash, page_metadata, status)
    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
    ON CONFLICT (url, source) DO UPDATE SET
      title = EXCLUDED.title,
      content_raw = EXCLUDED.content_raw,
      fetched_at = EXCLUDED.fetched_at,
      simhash = EXCLUDED.simhash,
      page_metadata = EXCLUDED.page_metadata,
      status = EXCLUDED.status
  `;
  
  try {
    const client = await pool.connect();
    
    try {
      await client.query(query, [
        pageData.url,
        pageData.title,
        pageData.content_raw,
        pageData.source,
        pageData.fetched_at,
        pageData.simhash || null,
        pageData.page_metadata || '{}',
        pageData.status || 'completed'
      ]);
      
      logger.info(`Raw page saved successfully: ${pageData.url}`);
      return true;
    } finally {
      client.release();
    }
  } catch (error) {
    logger.error(`Failed to save raw page ${pageData.url}: ${error}`);
    return false;
  }
}

/**
 * 根据URL获取原始页面数据
 */
export async function getRawPageByUrl(url: string): Promise<RawPage | null> {
  if (!pool) {
    logger.warn('Database not connected');
    return null;
  }
  
  const query = `
    SELECT id, url, title, content_raw, source, fetched_at, simhash, page_metadata, status, created_at
    FROM raw_pages
    WHERE url = $1 AND source = 'crawlee'
    ORDER BY created_at DESC
    LIMIT 1
  `;
  
  try {
    const client = await pool.connect();
    
    try {
      const result = await client.query(query, [url]);
      
      if (result.rows.length > 0) {
        const row = result.rows[0];
        return {
          id: row.id,
          url: row.url,
          title: row.title,
          content_raw: row.content_raw,
          source: row.source,
          fetched_at: row.fetched_at,
          simhash: row.simhash,
          page_metadata: row.page_metadata,
          status: row.status,
          created_at: row.created_at
        };
      }
    } finally {
      client.release();
    }
  } catch (error) {
    logger.error(`Failed to get raw page by URL ${url}: ${error}`);
  }
  
  return null;
}

/**
 * 获取数据库连接池状态
 */
export function getPoolStatus(): { connected: boolean; totalCount?: number; idleCount?: number; waitingCount?: number } {
  if (!pool) {
    return { connected: false };
  }
  
  return {
    connected: true,
    totalCount: pool.totalCount,
    idleCount: pool.idleCount,
    waitingCount: pool.waitingCount
  };
}