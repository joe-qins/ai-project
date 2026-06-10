"""
backend/main.py - FastAPI 应用入口（Python 3.7 兼容版）
"""
import sys
from pathlib import Path

# 确保 backend 目录在 Python 路径中（直接运行时）
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from api.health import router as health_router
from api.upload import router as upload_router
from api.tasks import router as tasks_router
from api.vision import router as vision_router

# ── 创建 FastAPI 实例 ─────────────────────────────────────────
app = FastAPI(
    title="课堂 AI 助手",
    description="课堂录制视频/音频 → 语音转文字 → AI 分析总结 → 推送企业微信家长群",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── 跨域配置（开发阶段允许所有来源）─────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 注册路由 ─────────────────────────────────────────────────
app.include_router(health_router)
app.include_router(upload_router)
app.include_router(tasks_router)
app.include_router(vision_router)


# ── 启动事件 ─────────────────────────────────────────────────
@app.on_event("startup")
async def on_startup():
    """应用启动时检查配置"""
    print("[OK] 课堂AI助手启动")
    print("   上传目录: {}".format(settings.upload_path))
    print("   Redis:    {}".format(settings.redis_url))
    print("   模型:     {}".format(settings.openai_model))
    print("   Whisper:  {}".format(settings.whisper_model))
    print("   企微推送: {}".format("开启" if settings.wechat_push_enabled else "关闭"))


# ── 直接运行 ─────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.app_port,
        reload=settings.debug,
    )
