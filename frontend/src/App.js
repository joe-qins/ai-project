import React, { useState, useRef, useCallback, useEffect } from "react";
import "./App.css";
import VisionPage from "./VisionPage";

const POLL_INTERVAL_MS = 3000;
const STATUS_LABELS = {
  pending: "⏳ 等待处理",
  processing: "⚙️ 处理中",
  done: "✅ 完成",
  failed: "❌ 失败",
};
const STATUS_CLASSES = {
  pending: "pending",
  processing: "processing",
  done: "done",
  failed: "failed",
};

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / 1048576).toFixed(1) + " MB";
}

function formatElapsed(seconds) {
  if (seconds < 60) return seconds + " 秒";
  return Math.floor(seconds / 60) + " 分 " + (seconds % 60) + " 秒";
}

function App() {
  const [page, setPage] = useState("home");
  const [file, setFile] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [taskData, setTaskData] = useState(null);
  const [polling, setPolling] = useState(false);
  const [error, setError] = useState(null);
  const [uploadStart, setUploadStart] = useState(null);
  const fileInputRef = useRef(null);
  const pollTimerRef = useRef(null);

  // ── 文件选择 ──
  const handleFileSelect = useCallback((selectedFile) => {
    if (!selectedFile) return;
    setFile(selectedFile);
    setError(null);
    setTaskData(null);
    setUploadProgress(0);
  }, []);

  const onDrop = useCallback((e) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files[0];
    if (f) handleFileSelect(f);
  }, [handleFileSelect]);

  const onDragOver = useCallback((e) => {
    e.preventDefault();
    setDragOver(true);
  }, []);

  const onDragLeave = useCallback(() => setDragOver(false), []);

  // ── 上传 ──
  const startUpload = useCallback(async () => {
    if (!file) return;
    setUploading(true);
    setUploadProgress(0);
    setTaskData(null);
    setError(null);
    setUploadStart(Date.now());

    const formData = new FormData();
    formData.append("file", file);

    try {
      const taskId = await new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open("POST", "/api/upload");
        xhr.upload.addEventListener("progress", (e) => {
          if (e.lengthComputable) {
            setUploadProgress(Math.round((e.loaded / e.total) * 100));
          }
        });
        xhr.onload = () => {
          if (xhr.status >= 200 && xhr.status < 300) {
            const res = JSON.parse(xhr.responseText);
            if (res.code === 0) resolve(res.data.task_id);
            else reject(new Error(res.msg));
          } else {
            try {
              const detail = JSON.parse(xhr.responseText).detail;
              reject(new Error(detail?.msg || `HTTP ${xhr.status}`));
            } catch {
              reject(new Error(`HTTP ${xhr.status}`));
            }
          }
        };
        xhr.onerror = () => reject(new Error("网络错误"));
        xhr.send(formData);
      });
      setUploading(false);
      setPolling(true);
      pollTask(taskId);
    } catch (err) {
      setUploading(false);
      setError("上传失败: " + err.message);
    }
  }, [file]);

  // ── 轮询 ──
  const pollTask = useCallback(async (taskId) => {
    const pollOnce = async () => {
      try {
        const res = await fetch(`/api/tasks/${taskId}`);
        const json = await res.json();
        if (json.code !== 0) return;
        const data = json.data;
        setTaskData(data);
        if (data.status === "done" || data.status === "failed") {
          setPolling(false);
        }
      } catch (err) {
        console.warn("轮询失败:", err);
      }
    };

    await pollOnce();
    pollTimerRef.current = setInterval(pollOnce, POLL_INTERVAL_MS);
  }, []);

  useEffect(() => {
    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, []);

  // ── 文件图标 ──
  const fileIcon = (name) => {
    const ext = name?.split(".").pop().toLowerCase();
    const icons = { mp4: "🎬", mp3: "🎵", wav: "🎵", m4a: "🎵", avi: "🎬", mov: "🎬", webm: "🎬", flac: "🎵" };
    return icons[ext] || "📄";
  };

  const elapsed =
    uploadStart && taskData && (taskData.status === "done" || taskData.status === "failed")
      ? formatElapsed(Math.round((Date.now() - uploadStart) / 1000))
      : null;

  if (page === "vision") {
    return <VisionPage onBack={() => setPage("home")} />;
  }

  return (
    <div className="app">
      <div className="nav-bar">
        <h1>📚 课堂 AI 助手</h1>
        <button className="nav-btn" onClick={() => setPage("vision")}>👁️ 图片识别</button>
      </div>
      <p className="subtitle">上传课堂录音/录像 → 自动转写 → AI 总结 → 推送家长群</p>

      {/* 上传卡片 */}
      <div className="card">
        <div
          className={`drop-zone ${dragOver ? "drag-over" : ""}`}
          onDrop={onDrop}
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onClick={() => fileInputRef.current?.click()}
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path strokeLinecap="round" strokeLinejoin="round"
              d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
          </svg>
          <p>将文件拖拽到此处</p>
          <p className="hint">或 <span className="browse-link" onClick={(e) => { e.stopPropagation(); fileInputRef.current?.click(); }}>点击选择文件</span></p>
          <p className="hint">支持：mp4 · mp3 · wav · m4a · avi · mov · webm（最大 500 MB）</p>
        </div>
        <input
          ref={fileInputRef}
          type="file"
          style={{ display: "none" }}
          accept=".mp4,.mp3,.wav,.m4a,.avi,.mov,.webm,.flac"
          onChange={(e) => handleFileSelect(e.target.files[0])}
        />

        {file && (
          <div className="file-info">
            <span className="file-icon">{fileIcon(file.name)}</span>
            <div>
              <div className="file-name">{file.name}</div>
              <div className="file-size">{formatBytes(file.size)}</div>
            </div>
          </div>
        )}

        <button className="upload-btn" disabled={!file || uploading} onClick={startUpload}>
          {uploading ? "上传中..." : file ? "上传并开始处理" : "请选择文件"}
        </button>

        {/* 上传进度 */}
        {uploading && (
          <div className="progress-wrap">
            <div className="progress-bar-bg">
              <div className="progress-bar" style={{ width: `${uploadProgress}%` }} />
            </div>
            <div className="progress-label">{uploadProgress}%</div>
          </div>
        )}
      </div>

      {/* 轮询中状态 */}
      {polling && !error && (
        <div className="card">
          <div className="polling-hint">
            <span className="spinner" />
            正在处理中，请稍候...
          </div>
        </div>
      )}

      {/* 状态结果卡片 */}
      {taskData && (
        <div className="card">
          <h2 className="card-title">处理状态</h2>
          <div className="info-row">
            <span className="label">任务 ID</span>
            <code className="task-id">{taskData.task_id}</code>
          </div>
          <div className="info-row">
            <span className="label">文件名</span>
            <span>{taskData.filename}</span>
          </div>
          <div className="info-row">
            <span className="label">状态</span>
            <span className={`status-badge status-${STATUS_CLASSES[taskData.status] || "pending"}`}>
              {polling && taskData.status === "processing" && <span className="spinner" />}
              {STATUS_LABELS[taskData.status] || taskData.status}
            </span>
          </div>
          {elapsed && (
            <div className="info-row">
              <span className="label">耗时</span>
              <span>{elapsed}</span>
            </div>
          )}

          {taskData.error && <div className="error-box">错误: {taskData.error}</div>}

          {taskData.result && (
            <div className="results">
              <div className="result-block">
                <h3>📝 课堂总结</h3>
                <div className="result-text">{taskData.result.summary || "（无）"}</div>
              </div>
              <div className="result-block">
                <h3>📋 今日作业</h3>
                <div className="result-text">{taskData.result.homework || "（无）"}</div>
              </div>
              <div className="result-block">
                <h3>🔊 转写预览（前 500 字）</h3>
                <div className="result-text transcript">{taskData.result.transcript_preview || "（无）"}</div>
              </div>
              <div className="info-row wechat-row">
                <span className="label">企业微信推送</span>
                <span>{taskData.result.wechat_sent ? "✅ 已推送" : "⚠️ 未推送"}</span>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 独立错误展示 */}
      {error && !taskData && (
        <div className="card">
          <div className="error-box">{error}</div>
          <button className="upload-btn" style={{ marginTop: 12 }} onClick={() => setError(null)}>
            重新选择文件
          </button>
        </div>
      )}
    </div>
  );
}

export default App;
