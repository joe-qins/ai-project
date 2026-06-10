# 课堂 AI 助手 - Classroom AI Assistant

## 项目简介
课堂录制 → 语音转文字 → AI 总结 + 作业提取 → 推送家长企业微信群

## 技术栈
- **后端**: Python + FastAPI
- **任务队列**: Celery + Redis
- **ASR**: OpenAI Whisper（本地部署）
- **AI 分析**: 大模型 API（支持私有化替换）
- **推送**: 企业微信 API
- **存储**: 本地文件系统 / MinIO（生产环境）
- **前端**: 微信小程序 / Web 上传页

## 项目结构
```
classroom-ai/
├── backend/          # FastAPI 后端服务
│   ├── api/          # 接口路由
│   ├── services/     # 业务逻辑
│   ├── models/       # 数据模型
│   └── tasks/        # Celery 异步任务
├── ai/               # AI 处理模块
│   ├── asr/          # 语音转文字
│   └── analysis/     # 内容分析
├── frontend/         # 上传端（Web）
├── deploy/           # 部署配置
└── docs/             # 文档
```

## 开发规范
- 中文注释
- 接口统一返回 `{"code": 0, "data": ..., "msg": "ok"}`
- 异步任务用 Celery，不阻塞接口

## 当前开发阶段
阶段一：云服务器 + API 模式，快速跑通流程
阶段二：私有化部署，替换本地模型
