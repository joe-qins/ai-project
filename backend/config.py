"""
backend/config.py - 配置管理
兼容 Python 3.7，使用 python-dotenv
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# 加载项目根目录和 backend 目录的 .env
env_root = Path(__file__).parent.parent / ".env"
env_local = Path(__file__).parent / ".env"
if env_root.exists():
    load_dotenv(dotenv_path=env_root)
if env_local.exists():
    load_dotenv(dotenv_path=env_local)


class Settings:
    """应用配置，读取环境变量或默认值"""

    # ----- 服务基础配置 -----
    app_port: int = int(os.getenv("APP_PORT", "8000"))
    debug: bool = os.getenv("DEBUG", "true").lower() == "true"
    upload_dir: str = os.getenv("UPLOAD_DIR", "../uploads")

    # ----- Redis -----
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # ----- OpenAI -----
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "sk-placeholder")
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o")

    # ----- Whisper -----
    whisper_model: str = os.getenv("WHISPER_MODEL", "base")
    whisper_language: str = os.getenv("WHISPER_LANGUAGE", "zh")

    # ----- 企业微信 -----
    wechat_webhook_url: str = os.getenv("WECHAT_WEBHOOK_URL", "")
    wechat_push_enabled: bool = os.getenv("WECHAT_PUSH_ENABLED", "true").lower() == "true"

    # ----- 文件限制 -----
    max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "500"))
    allowed_extensions: str = os.getenv("ALLOWED_EXTENSIONS", "mp4,mp3,wav,m4a,avi,mov,webm,flac")

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def allowed_ext_list(self):
        return [".{}".format(ext.strip().lower()) for ext in self.allowed_extensions.split(",")]

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        if not p.is_absolute():
            p = Path(__file__).parent / p
        p = p.resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p


# 全局单例
settings = Settings()
