"""
ai/analysis/summarize.py - AI 总结与作业提取
调用 OpenAI 兼容接口，支持自定义 base_url
"""
import json
import sys
from pathlib import Path
from typing import Dict, Any

from openai import AsyncOpenAI

# 将 backend 目录加入路径以复用 config
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))
from config import settings

from analysis.prompts import SYSTEM_PROMPT, ANALYZE_TEMPLATE, FALLBACK_TEMPLATE

# 初始化 OpenAI 客户端（支持自定义 base_url 兼容各类大模型服务）
_client = AsyncOpenAI(
    api_key=settings.openai_api_key,
    base_url=settings.openai_base_url,
)

# 超长转写文本截断阈值（字符数，约4000 token）
MAX_TRANSCRIPT_CHARS = 8000


async def analyze_transcript(transcript: str) -> Dict[str, Any]:
    """
    使用大模型分析课堂转写文本，提取总结和作业
    
    Args:
        transcript: Whisper 转写的完整文本
    
    Returns:
        {"summary": "...", "homework": "..."}
    """
    if not transcript or not transcript.strip():
        return {
            "summary": "转写内容为空，无法生成总结",
            "homework": "（无内容）",
        }

    # 超长文本截断，避免超出上下文窗口
    if len(transcript) > MAX_TRANSCRIPT_CHARS:
        print(f"[AI] 转写文本过长({len(transcript)}字符)，截断至 {MAX_TRANSCRIPT_CHARS} 字符")
        transcript = transcript[:MAX_TRANSCRIPT_CHARS] + "\n...(内容已截断)"

    prompt = ANALYZE_TEMPLATE.format(transcript=transcript)

    try:
        response = await _client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,       # 低随机性，输出更稳定
            max_tokens=1024,
            response_format={"type": "json_object"},  # 强制 JSON 输出
        )

        raw = response.choices[0].message.content or "{}"
        result = json.loads(raw)

        return {
            "summary": result.get("summary", "总结生成失败"),
            "homework": result.get("homework", "未提取到作业信息"),
        }

    except json.JSONDecodeError as e:
        print(f"[AI] JSON 解析失败: {e}，尝试备用提示词")
        return await _analyze_with_fallback(transcript)

    except Exception as e:
        print(f"[AI] 分析请求失败: {e}")
        # 返回降级结果，不阻断整体流程
        return {
            "summary": f"AI 分析失败（{type(e).__name__}），请检查 API 配置",
            "homework": "（分析失败，无法提取）",
        }


async def _analyze_with_fallback(transcript: str) -> Dict[str, Any]:
    """备用分析策略：使用更简洁的提示词，不强制 JSON 格式"""
    try:
        prompt = FALLBACK_TEMPLATE.format(
            transcript=transcript[:4000]  # 备用策略进一步截断
        )
        response = await _client.chat.completions.create(
            model=settings.openai_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=512,
        )
        raw = response.choices[0].message.content or ""
        # 尝试从返回文本中解析 JSON
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            result = json.loads(raw[start:end])
            return {
                "summary": result.get("summary", ""),
                "homework": result.get("homework", ""),
            }
        # 完全无法解析，返回原始文本
        return {"summary": raw[:300], "homework": "（提取失败）"}

    except Exception as e:
        print(f"[AI] 备用分析也失败: {e}")
        return {"summary": "分析失败", "homework": "提取失败"}
