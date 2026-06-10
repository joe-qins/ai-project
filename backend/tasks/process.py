"""
backend/tasks/process.py - 主处理 Celery 任务
流程: 转写(Whisper) → AI分析 → 企业微信推送
"""
import sys
import asyncio
from pathlib import Path

# 确保 backend 目录在路径中
sys.path.insert(0, str(Path(__file__).parent.parent))

from tasks.worker import celery_app
from models.task import TaskStatus, TaskResult
from services import storage as storage_svc
from services.wechat import push_to_wechat

# 导入 AI 模块（位于 ai/ 目录）
ai_root = Path(__file__).parent.parent.parent / "ai"
sys.path.insert(0, str(ai_root))

from asr.transcribe import transcribe_audio
from analysis.summarize import analyze_transcript


def _run_async(coro):
    """在同步 Celery 任务中运行异步函数"""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            raise RuntimeError("loop closed")
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


@celery_app.task(
    bind=True,
    name="tasks.process.process_classroom_video",
    max_retries=2,
    default_retry_delay=30,
)
def process_classroom_video(self, task_id: str) -> dict:
    """
    主处理任务
    
    Args:
        task_id: 任务 ID，对应 uploads/.tasks/{task_id}.json
    
    Returns:
        包含处理结果的字典
    """
    print(f"[Worker] 开始处理任务: {task_id}")

    # ── Step 0: 更新状态为处理中 ─────────────────────────────
    _run_async(storage_svc.update_task_status(task_id, TaskStatus.PROCESSING))

    # 读取任务信息
    task = _run_async(storage_svc.get_task(task_id))
    if task is None:
        raise ValueError(f"任务不存在: {task_id}")

    file_path = Path(task.file_path)
    if not file_path.exists():
        _run_async(storage_svc.update_task_status(
            task_id, TaskStatus.FAILED, error=f"文件不存在: {file_path}"
        ))
        return {"error": "file_not_found"}

    try:
        # ── Step 1: Whisper 语音转文字 ────────────────────────
        print(f"[Worker] Step 1: 开始 Whisper 转写 -> {file_path.name}")
        transcript = transcribe_audio(str(file_path))
        print(f"[Worker] 转写完成，共 {len(transcript)} 字符")

        # ── Step 2: AI 分析总结 & 提取作业 ────────────────────
        print(f"[Worker] Step 2: 开始 AI 分析")
        analysis = _run_async(analyze_transcript(transcript))
        summary = analysis.get("summary", "（总结生成失败）")
        homework = analysis.get("homework", "（未提取到作业）")
        print(f"[Worker] AI 分析完成")

        # ── Step 3: 推送企业微信 ────────────────────────────────
        print(f"[Worker] Step 3: 推送企业微信")
        wechat_ok = _run_async(push_to_wechat(
            summary=summary,
            homework=homework,
            filename=task.filename,
            transcript_preview=transcript,
        ))

        # ── Step 4: 保存结果 ────────────────────────────────────
        result = TaskResult(
            transcript=transcript,
            summary=summary,
            homework=homework,
            wechat_sent=wechat_ok,
        )
        _run_async(storage_svc.update_task_status(
            task_id, TaskStatus.DONE, result=result
        ))
        print(f"[Worker] 任务完成: {task_id}")
        return {"task_id": task_id, "status": "done"}

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        print(f"[Worker] 任务失败: {error_msg}")
        _run_async(storage_svc.update_task_status(
            task_id, TaskStatus.FAILED, error=error_msg
        ))
        # Celery 重试
        raise self.retry(exc=exc)
