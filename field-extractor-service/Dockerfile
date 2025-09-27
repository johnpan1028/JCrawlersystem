FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 尝试下载spaCy模型（如果失败也不影响容器构建）
RUN python -m spacy download en_core_web_sm || echo "English model download failed, will use regex only"
RUN python -m spacy download zh_core_web_sm || echo "Chinese model download failed, will use English model or regex only"

# 复制应用代码
COPY app/ ./app/

# 暴露端口
EXPOSE 8000

# 设置环境变量
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV PORT=8000

# 启动命令
CMD ["sh", "-c", "python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]