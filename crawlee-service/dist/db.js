"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.initDB = initDB;
exports.closeDB = closeDB;
exports.createTables = createTables;
exports.savePage = savePage;
exports.getPageByUrl = getPageByUrl;
exports.getPoolStatus = getPoolStatus;
const pg_1 = require("pg");
const logger_1 = require("./logger");
let pool = null;
async function initDB() {
    const databaseUrl = process.env.DATABASE_URL || 'postgresql://admin:secret@localhost:5432/crawler_db';
    try {
        pool = new pg_1.Pool({
            connectionString: databaseUrl,
            min: 1,
            max: 10,
            idleTimeoutMillis: 30000,
            connectionTimeoutMillis: 2000,
        });
        const client = await pool.connect();
        await client.query('SELECT NOW()');
        client.release();
        logger_1.logger.info('Database connection pool created successfully');
    }
    catch (error) {
        logger_1.logger.warn(`Failed to create database connection pool: ${error}`);
        pool = null;
    }
}
async function closeDB() {
    if (pool) {
        await pool.end();
        pool = null;
        logger_1.logger.info('Database connection pool closed');
    }
}
async function createTables() {
    if (!pool) {
        logger_1.logger.warn('Database not connected, skipping table creation');
        return;
    }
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
    const indexQueries = [
        'CREATE INDEX IF NOT EXISTS idx_pages_url ON pages(url);',
        'CREATE INDEX IF NOT EXISTS idx_pages_timestamp ON pages(timestamp);',
        'CREATE INDEX IF NOT EXISTS idx_pages_source ON pages(source);'
    ];
    try {
        const client = await pool.connect();
        try {
            await client.query(createTableQuery);
            for (const query of indexQueries) {
                await client.query(query);
            }
            logger_1.logger.info('Database tables created successfully');
        }
        finally {
            client.release();
        }
    }
    catch (error) {
        logger_1.logger.error(`Failed to create tables: ${error}`);
        throw error;
    }
}
async function savePage(pageData) {
    if (!pool) {
        logger_1.logger.warn('Database not connected, skipping save');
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
            logger_1.logger.info(`Page saved successfully: ${pageData.url}`);
            return true;
        }
        finally {
            client.release();
        }
    }
    catch (error) {
        logger_1.logger.error(`Failed to save page ${pageData.url}: ${error}`);
        return false;
    }
}
async function getPageByUrl(url) {
    if (!pool) {
        logger_1.logger.warn('Database not connected');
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
        }
        finally {
            client.release();
        }
    }
    catch (error) {
        logger_1.logger.error(`Failed to get page by URL ${url}: ${error}`);
    }
    return null;
}
function getPoolStatus() {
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
//# sourceMappingURL=db.js.map