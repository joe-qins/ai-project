"""
backend/api/upload.py - 文件上传接口
POST /api/upload
"""
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from config import settings
from services import storage as storage_svc

router = APIRouter()

# Celery 可选导入
try:
    from tasks.process import process_classroom_video
    HAS_CELERY = True
except (ImportError, Exception):
    HAS_CELERY = False


@router.post("/api/upload", tags=["核心功能"])
async def upload_file(file: UploadFile = File(...)):
    """
    上传课堂音视频文件
    
    - 检查文件扩展名和大小
    - 保存到本地
    - 创建任务记录
    - 提交 Celery 异步处理任务
    
    返回 task_id，前端用于轮询任务进度
    """
    # ── 验证文件扩展名 ──────────────────────────────────────────
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in settings.allowed_ext_list:
        raise HTTPException(
            status_code=400,
            detail={
                "code": 400,
                "data": None,
                "msg": "不支持的文件格式 '{}'，允许: {}".format(
                    suffix, ", ".join(settings.allowed_ext_list)
                ),
            },
        )

    # ── 读取文件内容（检查大小）─────────────────────────────────
    content = await file.read()
    if len(content) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=413,
            detail={
                "code": 413,
                "data": None,
                "msg": "文件过大，最大允许 {} MB".format(settings.max_file_size_mb),
            },
        )

    # ── 保存文件 ────────────────────────────────────────────────
    task_id, file_path = await storage_svc.save_upload_file(content, file.filename or "upload")

    # ── 创建任务记录 ─────────────────────────────────────────────
    task = await storage_svc.create_task(task_id, file.filename or "upload", file_path)

    # ── 提交 Celery 异步任务 ─────────────────────────────────────
    if HAS_CELERY:
        try:
            process_classroom_video.delay(task_id)
        except Exception as e:
            print("[Upload] Celery 提交失败: {}，任务将保持 pending 状态".format(e))
    else:
        print("[Upload] Celery 未安装，任务保持 pending 状态")

    return {
        "code": 0,
        "data": {
            "task_id": task_id,
            "filename": file.filename,
            "size_bytes": len(content),
            "status": task.status,
        },
        "msg": "上传成功，后台处理中",
    }
