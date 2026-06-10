"""
backend/config.py - 配置管理
从 .env 文件读取所有配置，通过 pydantic-settings 强类型管理
"""
from pathlib import Path
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置，所有字段均可通过环境变量或 .env 文件覆盖"""

    model_config = SettingsConfigDict(
        # 先查找项目根目录的 .env，再查找 backend/ 目录的 .env
        env_file=[Path(__file__).parent.parent / ".env", Path(__file__).parent / ".env"],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ----- 服务基础配置 -----
    app_port: int = 8000
    debug: bool = True
    upload_dir: str = "../uploads"

    # ----- Redis -----
    redis_url: str = "redis://localhost:6379/0"

    # ----- OpenAI -----
    openai_api_key: str = "sk-placeholder"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o"

    # ----- Whisper -----
    whisper_model: str = "base"
    whisper_language: str = "zh"

    # ----- 企业微信 -----
    wechat_webhook_url: str = ""
    wechat_push_enabled: bool = True

    # ----- 文件限制 -----
    max_file_size_mb: int = 500
    allowed_extensions: str = "mp4,mp3,wav,m4a,avi,mov,webm,flac"

    @property
    def max_file_size_bytes(self) -> int:
        """返回字节单位的最大文件大小"""
        return self.max_file_size_mb * 1024 * 1024

    @property
    def allowed_ext_list(self) -> List[str]:
        """返回允许扩展名列表（小写，带点前缀）"""
        return [f".{ext.strip().lower()}" for ext in self.allowed_extensions.split(",")]

    @property
    def upload_path(self) -> Path:
        """返回上传目录的绝对路径，自动创建"""
        p = Path(self.upload_dir)
        if not p.is_absolute():
            p = Path(__file__).parent / p
        p = p.resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p


# 全局单例
settings = Settings()
