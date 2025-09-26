-- 数据库初始化脚本
-- 创建爬虫数据表

CREATE TABLE IF NOT EXISTS pages (
    id SERIAL PRIMARY KEY,
    url TEXT NOT NULL,
    title TEXT,
    content TEXT,
    source TEXT NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_pages_url ON pages(url);
CREATE INDEX IF NOT EXISTS idx_pages_source ON pages(source);
CREATE INDEX IF NOT EXISTS idx_pages_timestamp ON pages(timestamp);

-- 插入示例数据（可选）
INSERT INTO pages (url, title, content, source) VALUES 
('https://example.com', 'Example Page', 'This is an example page content.', 'system')
ON CONFLICT DO NOTHING;

-- 显示表结构
\d pages;