import { Pool, PoolClient } from 'pg';
import { logger } from './logger';

// 数据库连接池
let pool: Pool | null = null;

// 页面数据接口
export interface Page {
  id?: number;
  url: string;
  title: string;
  content: string;
  source: string;
  timestamp: Date;
  created_at?: Date;
}

/**
 * 初始化数据库连接池
 */
export async function initDB(): Promise<void> {
  const databaseUrl = process.env.DATABASE_URL || 'postgresql://admin:secret@localhost:5432/crawler_db';
  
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
  
  // 创建pages表，与其他服务保持一致
  const createTableQuery = `
    CREATE TABLE IF NOT EXISTS pages (
      id SERIAL PRIMARY KEY,
      url VARCHAR(2048) NOT NULL,
      title TEXT,
      content TEXT,
      source VARCHAR(50) NOT NULL,
      timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
      created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );
  `;
  
  // 创建索引
  const indexQueries = [
    'CREATE INDEX IF NOT EXISTS idx_pages_url ON pages(url);',
    'CREATE INDEX IF NOT EXISTS idx_pages_timestamp ON pages(timestamp);',
    'CREATE INDEX IF NOT EXISTS idx_pages_source ON pages(source);'
  ];
  
  try {
    const client = await pool.connect();
    
    try {
      // 创建表
      await client.query(createTableQuery);
      
      // 创建索引
      for (const query of indexQueries) {
        await client.query(query);
      }
      
      logger.info('Database tables created successfully');
    } finally {
      client.release();
    }
  } catch (error) {
    logger.error(`Failed to create tables: ${error}`);
    throw error;
  }
}

/**
 * 保存页面数据到数据库
 */
export async function savePage(pageData: Omit<Page, 'id' | 'created_at'>): Promise<boolean> {
  if (!pool) {
    logger.warn('Database not connected, skipping save');
    return false;
  }
  
  const query = `
    INSERT INTO pages (url, title, content, source, timestamp)
    VALUES ($1, $2, $3, $4, $5)
  `;
  
  try {
    const client = await pool.connect();
    
    try {
      await client.query(query, [
        pageData.url,
        pageData.title,
        pageData.content,
        pageData.source,
        pageData.timestamp
      ]);
      
      logger.info(`Page saved successfully: ${pageData.url}`);
      return true;
    } finally {
      client.release();
    }
  } catch (error) {
    logger.error(`Failed to save page ${pageData.url}: ${error}`);
    return false;
  }
}

/**
 * 根据URL获取页面数据
 */
export async function getPageByUrl(url: string): Promise<Page | null> {
  if (!pool) {
    logger.warn('Database not connected');
    return null;
  }
  
  const query = `
    SELECT id, url, title, content, source, timestamp, created_at
    FROM pages
    WHERE url = $1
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
          content: row.content,
          source: row.source,
          timestamp: row.timestamp,
          created_at: row.created_at
        };
      }
    } finally {
      client.release();
    }
  } catch (error) {
    logger.error(`Failed to get page by URL ${url}: ${error}`);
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