FROM python:3.11-slim

# 安装系统依赖（ffmpeg 用于 Whisper 音频解码）
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

# 设置工作目录
WORKDIR /app

# 复制依赖文件并安装（利用 Docker 层缓存）
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY backend/ ./backend/
COPY ai/       ./ai/

# 创建上传目录
RUN mkdir -p /app/uploads

# 设置 Python 路径
ENV PYTHONPATH="/app/backend:/app/ai"

# 暴露端口
EXPOSE 8000

# 默认启动 FastAPI 服务
# 可通过 docker-compose command 覆盖，以便同一镜像复用启动 Celery worker
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
