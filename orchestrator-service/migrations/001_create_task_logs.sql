-- 创建task_logs表用于智能调度任务日志记录
-- Migration: 001_create_task_logs
-- Created: 2024-01-20

CREATE TABLE IF NOT EXISTS task_logs (
    id SERIAL PRIMARY KEY,
    task_id VARCHAR(255) UNIQUE NOT NULL,
    url TEXT NOT NULL,
    features JSONB DEFAULT '{}',
    chosen_path TEXT,
    status VARCHAR(50) DEFAULT 'pending',
    start_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP WITH TIME ZONE,
    duration FLOAT,
    steps JSONB DEFAULT '[]',
    result JSONB DEFAULT '{}',
    success BOOLEAN DEFAULT FALSE,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引以提高查询性能
CREATE INDEX IF NOT EXISTS idx_task_logs_task_id ON task_logs(task_id);
CREATE INDEX IF NOT EXISTS idx_task_logs_url ON task_logs(url);
CREATE INDEX IF NOT EXISTS idx_task_logs_status ON task_logs(status);
CREATE INDEX IF NOT EXISTS idx_task_logs_start_time ON task_logs(start_time);
CREATE INDEX IF NOT EXISTS idx_task_logs_success ON task_logs(success);
CREATE INDEX IF NOT EXISTS idx_task_logs_chosen_path ON task_logs(chosen_path);

-- 创建更新时间触发器
CREATE OR REPLACE FUNCTION update_task_logs_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_update_task_logs_updated_at
    BEFORE UPDATE ON task_logs
    FOR EACH ROW
    EXECUTE FUNCTION update_task_logs_updated_at();

-- 添加注释
COMMENT ON TABLE task_logs IS '智能调度任务日志表';
COMMENT ON COLUMN task_logs.task_id IS '任务唯一标识符';
COMMENT ON COLUMN task_logs.url IS '处理的URL';
COMMENT ON COLUMN task_logs.features IS '页面特征信息(JSON格式)';
COMMENT ON COLUMN task_logs.chosen_path IS '选择的执行路径';
COMMENT ON COLUMN task_logs.status IS '任务状态: pending, running, completed, failed';
COMMENT ON COLUMN task_logs.start_time IS '任务开始时间';
COMMENT ON COLUMN task_logs.end_time IS '任务结束时间';
COMMENT ON COLUMN task_logs.duration IS '任务执行时长(秒)';
COMMENT ON COLUMN task_logs.steps IS '执行步骤详情(JSON数组)';
COMMENT ON COLUMN task_logs.result IS '任务执行结果(JSON格式)';
COMMENT ON COLUMN task_logs.success IS '任务是否成功完成';
COMMENT ON COLUMN task_logs.error_message IS '错误信息(如果有)';