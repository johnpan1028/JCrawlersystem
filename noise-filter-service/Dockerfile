FROM python:3.11-slim

# ���ù���Ŀ¼
WORKDIR /app

# ���û�������
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PORT=8000

# ��װϵͳ����
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libxml2-dev \
    libxslt-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# ���������ļ�
COPY requirements.txt .

# ��װ Python ����
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ����Ӧ�ô���
COPY app/ ./app/

# ������ root �û�
RUN useradd --create-home --shell /bin/bash app && \
    chown -R app:app /app
USER app

# ��¶�˿�
EXPOSE 8000

# �������
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# ��������
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
