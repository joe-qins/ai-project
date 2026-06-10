# 课堂 AI 助手

> 课堂录制 → 语音转文字(Whisper) → AI 分析总结 + 提取作业 → 推送企业微信家长群

## 架构概览

```
音视频文件
    │
    ▼
POST /api/upload          ← FastAPI（接收文件，返回 task_id）
    │
    ▼
Celery Worker（Redis 队列）
    ├─ 1. Whisper ASR 转写
    ├─ 2. OpenAI 分析总结 & 提取作业
    └─ 3. 企业微信 Webhook 推送
```

## 技术栈

| 层 | 技术 |
|----|------|
| API 服务 | Python 3.11 / FastAPI / Uvicorn |
| 任务队列 | Celery + Redis |
| 语音识别 | openai-whisper |
| AI 分析 | OpenAI SDK（支持自定义 base_url） |
| 消息推送 | 企业微信 Webhook |
| 存储 | 本地文件系统（开发）|

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入真实配置
```

### 3. 启动 Redis（Docker）

```bash
docker run -d -p 6379:6379 redis:7-alpine
```

### 4. 启动 FastAPI 服务

```bash
cd backend
uvicorn main:app --reload --port 8000
```

### 5. 启动 Celery Worker

```bash
cd backend
celery -A tasks.worker.celery_app worker --loglevel=info
```

### 6. 访问前端

打开浏览器访问 `http://localhost:8000` 或直接打开 `frontend/index.html`

---

### 一键 Docker 部署

```bash
cd deploy
docker-compose up -d
```

## API 文档

启动后访问 `http://localhost:8000/docs`

| 接口 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/api/upload` | POST | 上传音视频文件 |
| `/api/tasks/{task_id}` | GET | 查询任务状态 |

## 目录结构

```
classroom-ai/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 配置管理
│   ├── api/
│   │   ├── upload.py        # 上传接口
│   │   ├── tasks.py         # 任务查询接口
│   │   └── health.py        # 健康检查
│   ├── models/
│   │   └── task.py          # 数据模型
│   ├── services/
│   │   ├── storage.py       # 文件存储
│   │   └── wechat.py        # 企业微信推送
│   └── tasks/
│       ├── worker.py        # Celery 配置
│       └── process.py       # 主处理任务
├── ai/
│   ├── asr/
│   │   └── transcribe.py    # Whisper 转写
│   └── analysis/
│       ├── summarize.py     # AI 总结分析
│       └── prompts.py       # Prompt 模板
├── frontend/
│   └── index.html           # Web 上传页面
├── deploy/
│   ├── docker-compose.yml
│   └── Dockerfile
├── uploads/                 # 上传文件目录（自动创建）
├── .env.example
├── .gitignore
└── requirements.txt
```

## 任务状态流转

```
pending → processing → done
                    ↘ failed
```
