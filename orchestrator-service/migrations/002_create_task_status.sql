-- 创建task_status表用于任务状态跟踪和心跳检测
-- Migration: 002_create_task_status
-- Created: 2024-01-21

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS task_status (
    task_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    url TEXT NOT NULL,
    task_type VARCHAR(50) NOT NULL DEFAULT 'crawl',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    current_step VARCHAR(50),
    progress INTEGER DEFAULT 0,
    total_steps INTEGER DEFAULT 0,
    completed_steps INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    started_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    completed_at TIMESTAMP WITH TIME ZONE,
    last_heartbeat TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL,
    heartbeat_interval INTEGER DEFAULT 30,
    error_message TEXT,
    error_details JSONB,
    result_data JSONB,
    metadata JSONB DEFAULT '{}'
);

-- 添加约束检查
ALTER TABLE task_status ADD CONSTRAINT ck_task_status_task_type 
    CHECK (task_type IN ('crawl', 'clean', 'export'));

ALTER TABLE task_status ADD CONSTRAINT ck_task_status_status 
    CHECK (status IN ('pending', 'running', 'completed', 'failed', 'timeout'));

ALTER TABLE task_status ADD CONSTRAINT ck_task_status_current_step 
    CHECK (current_step IN ('scout', 'crawl', 'use_colly', 'use_scrapy', 'use_playwright', 'extract', 'clean', 'run_cleaning', 'ai_cleanup', 'export', 'export_markdown', 'processing', 'completed'));

ALTER TABLE task_status ADD CONSTRAINT ck_task_status_progress 
    CHECK (progress >= 0 AND progress <= 100);

ALTER TABLE task_status ADD CONSTRAINT ck_task_status_completed_steps 
    CHECK (completed_steps >= 0);

ALTER TABLE task_status ADD CONSTRAINT ck_task_status_total_steps 
    CHECK (total_steps >= 0);

ALTER TABLE task_status ADD CONSTRAINT ck_task_status_heartbeat_interval 
    CHECK (heartbeat_interval > 0);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_task_status_task_id ON task_status(task_id);
CREATE INDEX IF NOT EXISTS idx_task_status_url ON task_status(url);
CREATE INDEX IF NOT EXISTS idx_task_status_status ON task_status(status);
CREATE INDEX IF NOT EXISTS idx_task_status_current_step ON task_status(current_step);
CREATE INDEX IF NOT EXISTS idx_task_status_created_at ON task_status(created_at);
CREATE INDEX IF NOT EXISTS idx_task_status_last_heartbeat ON task_status(last_heartbeat);
CREATE INDEX IF NOT EXISTS idx_task_status_task_type ON task_status(task_type);

-- 创建更新时间触发器
CREATE OR REPLACE FUNCTION update_task_status_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_task_status_updated_at
    BEFORE UPDATE ON task_status
    FOR EACH ROW
    EXECUTE FUNCTION update_task_status_updated_at();

-- 添加注释
COMMENT ON TABLE task_status IS '任务状态跟踪和心跳检测表';
COMMENT ON COLUMN task_status.task_id IS '任务唯一标识符(UUID)';
COMMENT ON COLUMN task_status.url IS '目标URL';
COMMENT ON COLUMN task_status.task_type IS '任务类型: crawl/clean/export';
COMMENT ON COLUMN task_status.status IS '任务状态: pending/running/completed/failed/timeout';
COMMENT ON COLUMN task_status.current_step IS '当前执行步骤';
COMMENT ON COLUMN task_status.progress IS '任务进度百分比 (0-100)';
COMMENT ON COLUMN task_status.total_steps IS '总步骤数';
COMMENT ON COLUMN task_status.completed_steps IS '已完成步骤数';
COMMENT ON COLUMN task_status.created_at IS '任务创建时间';
COMMENT ON COLUMN task_status.started_at IS '任务开始执行时间';
COMMENT ON COLUMN task_status.updated_at IS '最后更新时间';
COMMENT ON COLUMN task_status.completed_at IS '任务完成时间';
COMMENT ON COLUMN task_status.last_heartbeat IS '最后心跳时间';
COMMENT ON COLUMN task_status.heartbeat_interval IS '心跳间隔(秒)';
COMMENT ON COLUMN task_status.error_message IS '错误信息';
COMMENT ON COLUMN task_status.error_details IS '详细错误信息(JSON格式)';
COMMENT ON COLUMN task_status.result_data IS '任务执行结果数据(JSON格式)';
COMMENT ON COLUMN task_status.metadata IS '任务元数据(JSON格式)';