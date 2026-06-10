"""
backend/tasks/worker.py - Celery 配置
"""
from celery import Celery
from config import settings

celery_app = Celery(
    "classroom_ai",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_ignore_result=False,
)
