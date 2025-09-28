-- 创建双表架构：raw_pages 和 clean_pages
-- 用于支持原始数据和清洗后数据的分离存储

-- 创建原始页面数据表
CREATE TABLE IF NOT EXISTS raw_pages (
    id SERIAL PRIMARY KEY,
    url TEXT NOT NULL,
    title TEXT,
    content TEXT,
    html TEXT,
    source TEXT NOT NULL,
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 创建清洗后页面数据表
CREATE TABLE IF NOT EXISTS clean_pages (
    id SERIAL PRIMARY KEY,
    raw_page_id INTEGER REFERENCES raw_pages(id),
    url TEXT NOT NULL,
    title TEXT,
    content TEXT,
    extracted_content TEXT,
    filtered_content TEXT,
    is_duplicate BOOLEAN DEFAULT FALSE,
    extracted_fields JSONB,
    summary TEXT,
    tags TEXT[],
    quality_score FLOAT DEFAULT 0.0,
    processed_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_raw_pages_url ON raw_pages(url);
CREATE INDEX IF NOT EXISTS idx_raw_pages_source ON raw_pages(source);
CREATE INDEX IF NOT EXISTS idx_raw_pages_timestamp ON raw_pages(timestamp);

CREATE INDEX IF NOT EXISTS idx_clean_pages_url ON clean_pages(url);
CREATE INDEX IF NOT EXISTS idx_clean_pages_raw_page_id ON clean_pages(raw_page_id);
CREATE INDEX IF NOT EXISTS idx_clean_pages_quality_score ON clean_pages(quality_score);
CREATE INDEX IF NOT EXISTS idx_clean_pages_is_duplicate ON clean_pages(is_duplicate);
CREATE INDEX IF NOT EXISTS idx_clean_pages_processed_at ON clean_pages(processed_at);

-- 显示表结构
\d raw_pages;
\d clean_pages;