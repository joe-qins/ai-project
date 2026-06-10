"""
backend/api/vision.py - 图片识别分析接口
POST /api/vision/analyze  上传图片进行分析
"""
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse

from config import settings

router = APIRouter()

# 允许的图片扩展名
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}

# 最大 20MB
MAX_IMAGE_SIZE = 20 * 1024 * 1024


@router.get("/api/vision/health", tags=["图片识别"])
async def vision_health():
    """图片识别服务健康检查"""
    return {"code": 0, "data": {"status": "ok"}, "msg": "ok"}


@router.post("/api/vision/analyze", tags=["图片识别"])
async def analyze_image(file: UploadFile = File(...)):
    """
    上传图片进行分析（黑板板书 / 课件截图 / 白板）

    支持格式: jpg, png, gif, webp
    最大大小: 20MB
    """
    # ── 验证扩展名 ──
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail={
                "code": 400,
                "data": None,
                "msg": "不支持的图片格式 '{}'，允许: jpg, png, gif, webp".format(suffix),
            },
        )

    # ── 读取文件 ──
    content = await file.read()
    if len(content) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=413,
            detail={
                "code": 413,
                "data": None,
                "msg": "图片过大，最大允许 20MB",
            },
        )

    # ── 保存临时文件 ──
    from services.storage import save_upload_file
    task_id, file_path = await save_upload_file(content, file.filename or "vision_upload")

    # ── 调用 AI 分析 ──
    try:
        from ai.vision.analyze import analyze_classroom_image
        result = await analyze_classroom_image(str(file_path))
    except Exception as e:
        result = {
            "error": "图片分析失败: {}".format(str(e)),
            "content": "",
            "type": "other",
            "subjects": [],
            "formulas": [],
            "summary": "",
        }

    return {
        "code": 0,
        "data": {
            "filename": file.filename,
            "size_bytes": len(content),
            "analysis": result,
        },
        "msg": "ok",
    }
