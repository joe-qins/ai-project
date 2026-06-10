"""
backend/services/wechat.py - 企业微信 Webhook 推送服务
文档: https://developer.work.weixin.qq.com/document/path/91770
"""
import httpx
from typing import Optional

from config import settings


async def push_to_wechat(
    summary: str,
    homework: str,
    filename: str,
    transcript_preview: Optional[str] = None,
) -> bool:
    """
    推送课堂总结到企业微信群
    
    Args:
        summary: AI 生成的课堂总结
        homework: 提取的作业内容
        filename: 原始文件名（用于标注来源）
        transcript_preview: 转写文本预览（可选，截取前200字）
    
    Returns:
        True 表示推送成功，False 表示失败或推送已禁用
    """
    if not settings.wechat_push_enabled:
        print("[企业微信] 推送已禁用，跳过")
        return False

    if not settings.wechat_webhook_url:
        print("[企业微信] Webhook 地址未配置，跳过")
        return False

    # 构建 Markdown 消息内容
    lines = [
        "## 📚 课堂记录已处理完成",
        f"> 来源文件：`{filename}`",
        "",
        "### 📝 课堂总结",
        summary,
        "",
        "### 📋 今日作业",
        homework if homework else "（未检测到明确作业内容）",
    ]

    if transcript_preview:
        preview = transcript_preview[:200].replace("\n", " ")
        lines += ["", f"---", f"*转写预览：{preview}…*"]

    content = "\n".join(lines)

    payload = {
        "msgtype": "markdown",
        "markdown": {
            "content": content
        }
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(settings.wechat_webhook_url, json=payload)
            resp.raise_for_status()
            result = resp.json()
            if result.get("errcode") == 0:
                print(f"[企业微信] 推送成功: {result}")
                return True
            else:
                print(f"[企业微信] 推送失败，企业微信返回: {result}")
                return False
    except httpx.HTTPError as e:
        print(f"[企业微信] HTTP 请求异常: {e}")
        return False
    except Exception as e:
        print(f"[企业微信] 未知异常: {e}")
        return False
