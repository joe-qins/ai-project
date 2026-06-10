import React, { useState, useRef, useCallback } from "react";
import "./VisionPage.css";

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / 1048576).toFixed(1) + " MB";
}

function VisionPage({ onBack }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const fileInputRef = useRef(null);

  const handleFile = useCallback((f) => {
    if (!f) return;
    setFile(f);
    setResult(null);
    setError(null);

    // 预览
    const reader = new FileReader();
    reader.onload = (e) => setPreview(e.target.result);
    reader.readAsDataURL(f);
  }, []);

  const onDrop = useCallback((e) => {
    e.preventDefault();
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f);
  }, [handleFile]);

  const onDragOver = useCallback((e) => {
    e.preventDefault();
  }, []);

  const analyze = useCallback(async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/api/vision/analyze", {
        method: "POST",
        body: formData,
      });
      const json = await res.json();
      if (json.code !== 0) {
        setError(json.msg || "分析失败");
      } else {
        setResult(json.data.analysis);
      }
    } catch (err) {
      setError("请求失败: " + err.message);
    } finally {
      setLoading(false);
    }
  }, [file]);

  return (
    <div className="vision-page">
      {/* 顶部导航 */}
      <div className="vision-header">
        <button className="back-btn" onClick={onBack}>← 返回首页</button>
        <h1>👁️ 课堂图片识别</h1>
        <p className="subtitle">上传黑板板书 / 课件截图 / 白板，AI 自动识别并分析内容</p>
      </div>

      {/* 上传区 */}
      <div className="card">
        <div
          className="drop-zone"
          onDrop={onDrop}
          onDragOver={onDragOver}
          onClick={() => fileInputRef.current?.click()}
        >
          {preview ? (
            <img src={preview} alt="preview" className="preview-img" />
          ) : (
            <>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" style={{ width: 48, height: 48, marginBottom: 12, color: "#93c5fd" }}>
                <path strokeLinecap="round" strokeLinejoin="round"
                  d="M2.25 15.75l5.159-5.159a2.25 2.25 0 013.182 0l5.159 5.159m-1.5-1.5l1.409-1.409a2.25 2.25 0 013.182 0l2.909 2.909M3.75 21h16.5A2.25 2.25 0 0022.5 18.75V5.25A2.25 2.25 0 0020.25 3H3.75A2.25 2.25 0 001.5 5.25v13.5A2.25 2.25 0 003.75 21z" />
              </svg>
              <p>拖拽图片到此处，或点击选择</p>
              <p className="hint">支持 JPG · PNG · GIF · WebP（最大 20MB）</p>
            </>
          )}
        </div>
        <input
          ref={fileInputRef}
          type="file"
          style={{ display: "none" }}
          accept=".jpg,.jpeg,.png,.gif,.webp"
          onChange={(e) => handleFile(e.target.files[0])}
        />

        {file && !preview?.startsWith("data:image") && (
          <div className="file-info">
            <span>📷</span>
            <div>
              <div className="file-name">{file.name}</div>
              <div className="file-size">{formatBytes(file.size)}</div>
            </div>
          </div>
        )}

        <button
          className="upload-btn"
          disabled={!file || loading}
          onClick={analyze}
        >
          {loading ? (
            <span><span className="spinner" /> 分析中...</span>
          ) : file ? "开始识别" : "请选择图片"}
        </button>
      </div>

      {/* 错误 */}
      {error && (
        <div className="card">
          <div className="error-box">{error}</div>
        </div>
      )}

      {/* 结果 */}
      {result && (
        <div className="card">
          <h2 className="card-title">识别结果</h2>

          {result.error ? (
            <div className="error-box">{result.error}</div>
          ) : (
            <>
              {/* 图片类型 */}
              <div className="vision-tags">
                <span className="tag tag-type">{result.type === "blackboard" ? "📋 黑板" : result.type === "slide" ? "📽️ 课件" : result.type === "whiteboard" ? "📝 白板" : "🖼️ 其他"}</span>
                {result.subjects?.map((s, i) => (
                  <span key={i} className="tag tag-subject">{s}</span>
                ))}
              </div>

              {/* 内容 */}
              <div className="result-block">
                <h3>📖 识别内容</h3>
                <div className="result-text">{result.content || "（未识别到文字内容）"}</div>
              </div>

              {/* 公式 */}
              {result.formulas?.length > 0 && (
                <div className="result-block">
                  <h3>📐 公式 / 方程式</h3>
                  <div className="result-text">{result.formulas.map((f, i) => <div key={i} className="formula-line">{f}</div>)}</div>
                </div>
              )}

              {/* 总结 */}
              {result.summary && (
                <div className="result-block">
                  <h3>💡 总结</h3>
                  <div className="result-text summary-text">{result.summary}</div>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}

export default VisionPage;
