"""
backend/tasks/worker.py - Celery Worker 配置
"""
import sys
from pathlib import Path

# 将 backend 目录加入 Python 路径，确保 Celery worker 能导入模块
sys.path.insert(0, str(Path(__file__).parent.parent))

from celery import Celery
from config import settings

# 创建 Celery 应用实例
celery_app = Celery(
    "classroom_ai",
    broker=settings.redis_url,       # 任务消息队列
    backend=settings.redis_url,      # 任务结果存储
    include=["tasks.process"],       # 自动发现任务模块
)

# Celery 配置
celery_app.conf.update(
    # 任务序列化格式
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # 时区
    timezone="Asia/Shanghai",
    enable_utc=True,
    # 任务结果过期时间（24小时）
    result_expires=86400,
    # 任务失败时重试策略
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    # Worker 并发数（1个进程处理，避免 GPU 显存冲突）
    worker_concurrency=1,
    # 日志级别
    worker_hijack_root_logger=False,
)

if __name__ == "__main__":
    celery_app.start()
