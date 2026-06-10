"""
backend/models/task.py - 任务数据模型
"""
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field
import time


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"       # 等待处理
    PROCESSING = "processing" # 处理中
    DONE = "done"             # 完成
    FAILED = "failed"         # 失败


class TaskResult(BaseModel):
    """任务处理结果"""
    transcript: Optional[str] = None    # 转写文本
    summary: Optional[str] = None       # AI 总结
    homework: Optional[str] = None      # 提取的作业内容
    wechat_sent: bool = False           # 是否已推送企业微信


class Task(BaseModel):
    """任务模型"""
    task_id: str                                      # 任务唯一 ID
    filename: str                                     # 原始文件名
    file_path: str                                    # 服务器存储路径
    status: TaskStatus = TaskStatus.PENDING           # 当前状态
    created_at: float = Field(default_factory=time.time)   # 创建时间戳
    updated_at: float = Field(default_factory=time.time)   # 最后更新时间戳
    error: Optional[str] = None                       # 错误信息（失败时填充）
    result: Optional[TaskResult] = None               # 处理结果


class UploadResponse(BaseModel):
    """上传接口响应"""
    code: int = 0
    data: dict
    msg: str = "ok"


class TaskResponse(BaseModel):
    """任务查询响应"""
    code: int = 0
    data: Optional[Any] = None
    msg: str = "ok"
