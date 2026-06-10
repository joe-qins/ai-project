"""
backend/services/storage.py - 文件存储服务
负责文件的保存、读取和任务状态的持久化（JSON 文件模拟数据库）
"""
import json
import uuid
import time
from pathlib import Path
from typing import Optional

import aiofiles

from config import settings
from models.task import Task, TaskStatus, TaskResult


# 任务状态存储目录（在上传目录下创建 .tasks 子目录）
def _tasks_dir() -> Path:
    d = settings.upload_path / ".tasks"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _task_file(task_id: str) -> Path:
    return _tasks_dir() / "{}.json".format(task_id)


# ── 文件保存 ──────────────────────────────────────────────────


async def save_upload_file(file_content: bytes, original_filename: str):
    """
    保存上传的文件到本地，返回 (task_id, 文件绝对路径)
    文件命名规则: {task_id}_{original_filename}，避免重名冲突
    """
    task_id = str(uuid.uuid4())
    # 保留原始扩展名，前缀加 task_id
    suffix = Path(original_filename).suffix.lower()
    save_name = "{}{}".format(task_id, suffix)
    save_path = settings.upload_path / save_name

    async with aiofiles.open(str(save_path), "wb") as f:
        await f.write(file_content)

    return task_id, save_path


# ── 任务 CRUD ─────────────────────────────────────────────────


async def create_task(task_id: str, filename: str, file_path: Path) -> Task:
    """创建任务记录并持久化到 JSON 文件"""
    task = Task(
        task_id=task_id,
        filename=filename,
        file_path=str(file_path),
    )
    await _save_task(task)
    return task


async def get_task(task_id: str) -> Optional[Task]:
    """读取任务，不存在返回 None"""
    path = _task_file(task_id)
    if not path.exists():
        return None
    async with aiofiles.open(str(path), "r", encoding="utf-8") as f:
        data = json.loads(await f.read())
    return Task(**data)


async def update_task_status(
    task_id: str,
    status: TaskStatus,
    error: Optional[str] = None,
    result: Optional[TaskResult] = None,
) -> Optional[Task]:
    """更新任务状态"""
    task = await get_task(task_id)
    if task is None:
        return None
    task.status = status
    task.updated_at = time.time()
    if error is not None:
        task.error = error
    if result is not None:
        task.result = result
    await _save_task(task)
    return task


async def _save_task(task: Task) -> None:
    """将任务序列化为 JSON 并写入文件"""
    path = _task_file(task.task_id)
    # pydantic v1 使用 .json() 方法
    async with aiofiles.open(str(path), "w", encoding="utf-8") as f:
        await f.write(task.json(indent=2, ensure_ascii=False))
