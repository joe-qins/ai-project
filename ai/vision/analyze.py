"""
ai/vision/analyze.py - 图片识别分析模块
调用 GPT-4o Vision API 分析课堂课件/黑板图片
"""
import base64
import json
import sys
from pathlib import Path
from typing import Optional

from openai import AsyncOpenAI

# 将 backend 目录加入路径以复用 config
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))
from config import settings

_client = AsyncOpenAI(
    api_key=settings.openai_api_key,
    base_url=settings.openai_base_url,
)


async def analyze_classroom_image(image_path: str) -> dict:
    """
    分析课堂图片（黑板板书 / 课件 / 白板）

    返回结构化识别结果：
    {
        "content": "黑板/课件上写了什么...",
        "type": "blackboard|slide|whiteboard|other",
        "subjects": ["数学", "函数"],
        "formulas": ["y=ax²+bx+c", "..."],
    }
    """
    # 读取图片并 base64 编码
    image_path = Path(image_path)
    if not image_path.exists():
        return {"error": "图片文件不存在: {}".format(image_path)}

    with open(str(image_path), "rb") as f:
        image_data = f.read()

    image_b64 = base64.b64encode(image_data).decode("utf-8")

    # 推断 MIME 类型
    suffix = image_path.suffix.lower()
    mime_map = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".png": "image/png", ".gif": "image/gif",
        ".webp": "image/webp",
    }
    mime = mime_map.get(suffix, "image/png")

    data_url = "data:{};base64,{}".format(mime, image_b64)

    prompt = """
你是一个课堂图片分析助手。请识别图片中的内容，按 JSON 格式返回：

{
    "content": "图片中的文字内容（识别黑板/课件上的所有文字）",
    "type": "图片类型：blackboard(黑板) / slide(课件PPT) / whiteboard(白板) / other(其他)",
    "subjects": ["涉及学科列表"],
    "formulas": ["数学公式、化学方程式等列表，没有则留空"],
    "summary": "一句话总结图片内容"
}

注意：
- 如果图片包含数学公式，用 LaTeX 格式写出
- 如果看不清楚，如实说明
- 仅输出 JSON，不要多余文字
"""

    try:
        response = await _client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": data_url, "detail": "high"}},
                    ],
                }
            ],
            temperature=0.2,
            max_tokens=2048,
        )

        raw = response.choices[0].message.content or "{}"

        # 提取 JSON（模型可能额外输出文字）
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            result = json.loads(raw[start:end])
        else:
            result = json.loads(raw)

        return result

    except json.JSONDecodeError as e:
        return {
            "content": raw if raw else "",
            "type": "other",
            "subjects": [],
            "formulas": [],
            "summary": "JSON 解析失败: {}".format(e),
            "_raw": raw,
        }

    except Exception as e:
        return {
            "error": "图片分析失败: {}".format(str(e)),
            "content": "",
            "type": "other",
            "subjects": [],
            "formulas": [],
            "summary": "",
        }
