"""
backend/api/tasks.py - 任务状态查询接口
GET /api/tasks/{task_id}
"""
from fastapi import APIRouter, HTTPException

from services import storage as storage_svc

router = APIRouter()


@router.get("/api/tasks/{task_id}", tags=["核心功能"])
async def get_task_status(task_id: str):
    """
    查询任务处理状态
    
    - pending    : 等待处理
    - processing : 正在处理（转写/分析/推送）
    - done       : 全部完成
    - failed     : 处理失败（error 字段含错误信息）
    """
    task = await storage_svc.get_task(task_id)
    if task is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": 404,
                "data": None,
                "msg": f"任务不存在: {task_id}",
            },
        )

    data = {
        "task_id": task.task_id,
        "filename": task.filename,
        "status": task.status,
        "created_at": task.created_at,
        "updated_at": task.updated_at,
    }

    # 失败时附加错误信息
    if task.error:
        data["error"] = task.error

    # 完成时附加结果
    if task.result:
        data["result"] = {
            "summary": task.result.summary,
            "homework": task.result.homework,
            "wechat_sent": task.result.wechat_sent,
            # 转写文本可能很长，截取前500字用于预览
            "transcript_preview": (task.result.transcript or "")[:500],
        }

    return {
        "code": 0,
        "data": data,
        "msg": "ok",
    }
