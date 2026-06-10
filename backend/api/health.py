"""
backend/api/health.py - 健康检查接口
GET /health
"""
import time
from fastapi import APIRouter
import redis as redis_lib

from config import settings

router = APIRouter()


@router.get("/health", tags=["运维"])
async def health_check():
    """
    健康检查接口，检测 Redis 连接是否正常
    返回服务状态和各组件检查结果
    """
    checks = {}

    # 检查 Redis 连通性
    try:
        r = redis_lib.from_url(settings.redis_url, socket_connect_timeout=2)
        r.ping()
        checks["redis"] = "ok"
    except Exception as e:
        checks["redis"] = f"error: {e}"

    # 检查上传目录是否可写
    try:
        test_file = settings.upload_path / ".health_check"
        test_file.write_text("ok")
        test_file.unlink()
        checks["upload_dir"] = "ok"
    except Exception as e:
        checks["upload_dir"] = f"error: {e}"

    all_ok = all(v == "ok" for v in checks.values())

    return {
        "code": 0 if all_ok else 1,
        "data": {
            "status": "healthy" if all_ok else "degraded",
            "timestamp": time.time(),
            "checks": checks,
        },
        "msg": "ok" if all_ok else "部分组件异常",
    }
