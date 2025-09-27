-- JCrawlersystem 数据库架构设计
-- PostgreSQL 15 兼容
-- 创建时间: 2025-01-26

-- 删除已存在的表（按依赖关系逆序）
DROP TABLE IF EXISTS dedup_records CASCADE;
DROP TABLE IF EXISTS clean_pages CASCADE;
DROP TABLE IF EXISTS raw_pages CASCADE;

-- 创建扩展（如果需要）
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ========================================
-- 表1: raw_pages (原始爬虫数据)
-- ========================================
CREATE TABLE raw_pages (
    id SERIAL PRIMARY KEY,
    url TEXT NOT NULL,
    title TEXT,
    content_raw TEXT,
    source VARCHAR(50) NOT NULL CHECK (source IN ('colly', 'scrapy', 'crawlee', 'playwright')),
    fetched_at TIMESTAMPTZ DEFAULT NOW(),
    simhash BIGINT,  -- 用于去重检测的simhash值
    metadata JSONB DEFAULT '{}',  -- 额外的元数据信息
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    
    -- 唯一约束：同一来源不能有重复URL
    CONSTRAINT uk_raw_pages_url_source UNIQUE(url, source)
);

-- raw_pages 索引
CREATE INDEX idx_raw_pages_url ON raw_pages(url);
CREATE INDEX idx_raw_pages_source ON raw_pages(source);
CREATE INDEX idx_raw_pages_fetched_at ON raw_pages(fetched_at);
CREATE INDEX idx_raw_pages_simhash ON raw_pages(simhash) WHERE simhash IS NOT NULL;
CREATE INDEX idx_raw_pages_status ON raw_pages(status);
CREATE INDEX idx_raw_pages_metadata ON raw_pages USING GIN(metadata);

-- ========================================
-- 表2: clean_pages (清理后的数据)
-- ========================================
CREATE TABLE clean_pages (
    id SERIAL PRIMARY KEY,
    raw_page_id INTEGER NOT NULL,
    content_clean TEXT,
    summary TEXT,
    tags TEXT[] DEFAULT '{}',  -- 分类标签数组
    fields JSONB DEFAULT '{}',  -- 结构化字段 (author, price, publish_time等)
    cleaned_at TIMESTAMPTZ DEFAULT NOW(),
    quality_score NUMERIC(3,2) DEFAULT 0.0 CHECK (quality_score >= 0.0 AND quality_score <= 1.0),
    
    -- 外键约束：关联到raw_pages
    CONSTRAINT fk_clean_pages_raw_page_id 
        FOREIGN KEY (raw_page_id) 
        REFERENCES raw_pages(id) 
        ON DELETE CASCADE,
    
    -- 唯一约束：每个raw_page只能有一个clean_page
    CONSTRAINT uk_clean_pages_raw_page_id UNIQUE(raw_page_id)
);

-- clean_pages 索引
CREATE INDEX idx_clean_pages_raw_page_id ON clean_pages(raw_page_id);
CREATE INDEX idx_clean_pages_cleaned_at ON clean_pages(cleaned_at);
CREATE INDEX idx_clean_pages_quality_score ON clean_pages(quality_score);
CREATE INDEX idx_clean_pages_tags ON clean_pages USING GIN(tags);
CREATE INDEX idx_clean_pages_fields ON clean_pages USING GIN(fields);

-- ========================================
-- 表3: dedup_records (去重检测记录)
-- ========================================
CREATE TABLE dedup_records (
    id SERIAL PRIMARY KEY,
    raw_page_id INTEGER NOT NULL,
    duplicate_of INTEGER,  -- 指向被认为是重复的原始页面ID
    similarity_score NUMERIC(5,4) DEFAULT 0.0000 CHECK (similarity_score >= 0.0000 AND similarity_score <= 1.0000),
    detection_method VARCHAR(20) DEFAULT 'simhash' CHECK (detection_method IN ('simhash', 'content_hash', 'url_pattern', 'manual')),
    detected_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- 外键约束
    CONSTRAINT fk_dedup_records_raw_page_id 
        FOREIGN KEY (raw_page_id) 
        REFERENCES raw_pages(id) 
        ON DELETE CASCADE,
    
    CONSTRAINT fk_dedup_records_duplicate_of 
        FOREIGN KEY (duplicate_of) 
        REFERENCES raw_pages(id) 
        ON DELETE SET NULL
);

-- dedup_records 索引
CREATE INDEX idx_dedup_records_raw_page_id ON dedup_records(raw_page_id);
CREATE INDEX idx_dedup_records_duplicate_of ON dedup_records(duplicate_of) WHERE duplicate_of IS NOT NULL;
CREATE INDEX idx_dedup_records_similarity_score ON dedup_records(similarity_score);
CREATE INDEX idx_dedup_records_detection_method ON dedup_records(detection_method);
CREATE INDEX idx_dedup_records_detected_at ON dedup_records(detected_at);

-- ========================================
-- 创建视图：便于查询
-- ========================================

-- 视图1: 完整的页面信息（raw + clean）
CREATE VIEW v_complete_pages AS
SELECT 
    rp.id as raw_id,
    rp.url,
    rp.title,
    rp.source,
    rp.fetched_at,
    rp.simhash,
    rp.status as raw_status,
    cp.id as clean_id,
    cp.content_clean,
    cp.summary,
    cp.tags,
    cp.fields,
    cp.cleaned_at,
    cp.quality_score
FROM raw_pages rp
LEFT JOIN clean_pages cp ON rp.id = cp.raw_page_id;

-- 视图2: 去重统计信息
CREATE VIEW v_dedup_stats AS
SELECT 
    rp.source,
    COUNT(*) as total_pages,
    COUNT(dr.id) as duplicate_count,
    ROUND(COUNT(dr.id)::NUMERIC / COUNT(*)::NUMERIC * 100, 2) as duplicate_percentage
FROM raw_pages rp
LEFT JOIN dedup_records dr ON rp.id = dr.raw_page_id
GROUP BY rp.source;

-- ========================================
-- 创建函数：自动计算simhash
-- ========================================
CREATE OR REPLACE FUNCTION calculate_simhash(content TEXT)
RETURNS BIGINT AS $$
BEGIN
    -- 简单的hash计算，实际项目中应该使用更复杂的simhash算法
    RETURN abs(hashtext(content));
END;
$$ LANGUAGE plpgsql;

-- ========================================
-- 创建触发器：自动更新simhash
-- ========================================
CREATE OR REPLACE FUNCTION update_simhash_trigger()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.content_raw IS NOT NULL AND NEW.simhash IS NULL THEN
        NEW.simhash := calculate_simhash(NEW.content_raw);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER tr_raw_pages_simhash
    BEFORE INSERT OR UPDATE ON raw_pages
    FOR EACH ROW
    EXECUTE FUNCTION update_simhash_trigger();

-- ========================================
-- 插入示例数据（用于测试）
-- ========================================
INSERT INTO raw_pages (url, title, content_raw, source) VALUES 
('https://example.com/page1', 'Example Page 1', 'This is the content of example page 1', 'colly'),
('https://example.com/page2', 'Example Page 2', 'This is the content of example page 2', 'scrapy'),
('https://example.com/page3', 'Example Page 3', 'This is the content of example page 3', 'crawlee')
ON CONFLICT (url, source) DO NOTHING;

-- ========================================
-- 权限设置（如果需要）
-- ========================================
-- GRANT SELECT,