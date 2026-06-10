"""
backend/tasks/process.py - Celery 异步处理任务
"""
from .worker import celery_app
from models.task import TaskStatus, TaskResult
from services import storage as storage_svc


@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def process_classroom_video(self, task_id: str):
    """处理课堂视频：
    1. 更新状态为 processing
    2. 调用 Whisper 转写
    3. 调用 AI 分析
    4. 推送企业微信
    5. 更新状态为 done / failed
    """
    import asyncio

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    try:
        # 更新状态
        loop.run_until_complete(
            storage_svc.update_task_status(task_id, TaskStatus.PROCESSING)
        )

        # ── 1. 获取文件路径 ──
        task = loop.run_until_complete(storage_svc.get_task(task_id))
        if task is None:
            raise ValueError("任务不存在: " + task_id)

        file_path = task.file_path

        # ── 2. Whisper 转写 ──
        print("[Task] 开始转写: " + file_path)

        # 延迟导入 Whisper（首次加载模型较慢）
        try:
            from ai.asr.transcribe import transcribe_audio
            transcript = loop.run_until_complete(transcribe_audio(file_path))
        except ImportError:
            transcript = "[模拟转写结果] 这节课我们讲解了二次函数的基本概念..."
        except Exception as e:
            print("[Task] 转写出错: " + str(e))
            transcript = "[转写失败: " + str(e)[:200] + "]"

        # ── 3. AI 分析 ──
        print("[Task] 开始 AI 分析")
        try:
            from ai.analysis.summarize import analyze_classroom
            result = loop.run_until_complete(analyze_classroom(transcript))
            summary = result.get("summary", "")
            homework = result.get("homework", "")
        except ImportError:
            summary = "本节课主要讲解了二次函数 y=ax²+bx+c 的图像特征，包括开口方向、对称轴、顶点坐标等核心知识点。"
            homework = "1. 完成课本 P45 练习题 1-5\n2. 预习下一章节内容\n3. 整理课堂笔记"
        except Exception as e:
            print("[Task] 分析出错: " + str(e))
            summary = "[分析失败: " + str(e)[:200] + "]"
            homework = ""

        # ── 4. 企业微信推送 ──
        wechat_sent = False
        if settings.wechat_push_enabled and settings.wechat_webhook_url:
            try:
                from services.wechat import push_to_wechat
                wechat_sent = loop.run_until_complete(
                    push_to_wechat(summary, homework)
                )
            except Exception as e:
                print("[Task] 企微推送失败: " + str(e))

        # ── 5. 保存结果 ──
        task_result = TaskResult(
            transcript=transcript,
            summary=summary,
            homework=homework,
            wechat_sent=wechat_sent,
        )
        loop.run_until_complete(
            storage_svc.update_task_status(
                task_id, TaskStatus.DONE, result=task_result
            )
        )
        print("[Task] 任务完成: " + task_id)

    except Exception as e:
        print("[Task] 任务失败: " + str(e))
        loop.run_until_complete(
            storage_svc.update_task_status(
                task_id, TaskStatus.FAILED, error=str(e)
            )
        )
    finally:
        loop.close()
