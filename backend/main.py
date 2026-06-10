"""
backend/main.py - FastAPI 应用入口
"""
import sys
from pathlib import Path

# 确保 backend 目录在 Python 路径中（直接运行时）
sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from config import settings
from api.health import router as health_router
from api.upload import router as upload_router
from api.tasks import router as tasks_router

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

# ── 前端静态文件（可选）──────────────────────────────────────
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

    @app.get("/", include_in_schema=False)
    async def serve_index():
        """返回前端页面"""
        return FileResponse(str(frontend_dir / "index.html"))


# ── 启动事件 ─────────────────────────────────────────────────
@app.on_event("startup")
async def on_startup():
    """应用启动时检查配置"""
    print("[OK] 课堂AI助手启动")
    print(f"   上传目录: {settings.upload_path}")
    print(f"   Redis:    {settings.redis_url}")
    print(f"   模型:     {settings.openai_model}")
    print(f"   Whisper:  {settings.whisper_model}")
    print(f"   企微推送: {'开启' if settings.wechat_push_enabled else '关闭'}")


# ── 直接运行 ─────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.app_port,
        reload=settings.debug,
    )
