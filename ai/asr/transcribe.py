"""
ai/asr/transcribe.py - Whisper 语音转文字模块
支持 mp4/mp3/wav/m4a 等格式，自动提取音频轨道
"""
import sys
import os
from pathlib import Path
from typing import Optional

import whisper

# 将 backend 目录加入路径以复用 config
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))
from config import settings

# 模型缓存（进程内单例，避免重复加载）
_model: Optional[whisper.Whisper] = None


def _get_model() -> whisper.Whisper:
    """懒加载 Whisper 模型（首次调用时加载，后续复用）"""
    global _model
    if _model is None:
        print(f"[ASR] 加载 Whisper 模型: {settings.whisper_model}（首次加载可能较慢）")
        _model = whisper.load_model(settings.whisper_model)
        print(f"[ASR] 模型加载完成")
    return _model


def transcribe_audio(file_path: str) -> str:
    """
    使用 Whisper 对音视频文件进行语音转文字
    
    Args:
        file_path: 音视频文件的本地绝对路径
    
    Returns:
        转写的文本字符串
    
    Raises:
        FileNotFoundError: 文件不存在
        RuntimeError: 转写失败
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    print(f"[ASR] 开始转写: {path.name}（大小: {path.stat().st_size / 1024 / 1024:.1f} MB）")

    model = _get_model()

    try:
        result = model.transcribe(
            str(path),
            language=settings.whisper_language if settings.whisper_language != "auto" else None,
            verbose=False,           # 不打印逐段进度（减少日志噪声）
            fp16=False,              # CPU 推理时关闭 FP16
            condition_on_previous_text=True,  # 利用上下文提升连贯性
        )

        transcript: str = result.get("text", "").strip()
        print(f"[ASR] 转写完成，共 {len(transcript)} 字符，语言: {result.get('language', '未知')}")

        if not transcript:
            return "（未识别到有效语音内容）"

        return transcript

    except Exception as e:
        raise RuntimeError(f"Whisper 转写失败: {e}") from e
