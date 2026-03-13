import asyncio
import random
import httpx
from datetime import datetime
from google import genai
from twikit import Client

# ================= 配置区 =================
TARGET_USERS = ['Be4oreU', 'Wangxianseng001']
GEMINI_API_KEY = "AIzaSyBGFv5Lfmeo5jbS3LuH3aglStTt1o5hAO0"
FEISHU_WEBHOOK_URL = "https://open.feishu.cn/open-apis/bot/v2/hook/b7b91337-160c-46cd-92b5-8114dccbcc9c"


# ==========================================

class GeminiSummarizer:
    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    async def summarize(self, text):
        try:
            if not text or len(text) < 5: return "（内容较短）"
            # 修正 404 模型路径问题
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model="gemini-1.5-flash",
                contents=f"请总结推文要点：\n{text}"
            )
            return response.text.strip()
        except:
            return "AI 总结失败"


# ... (前面的导入和 Summarizer 类保持不变)

async def monitor():
    client = Client('en-US')

    try:
        client.load_cookies('cookies.json')
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 监控系统就绪，优先保障原文推送...")
    except Exception as e:
        print(f"❌ 启动失败: {e}")
        return

    summarizer = GeminiSummarizer()
    last_ids = {user: None for user in TARGET_USERS}

    while True:
        random.shuffle(TARGET_USERS)
        for target_user in TARGET_USERS:
            try:
                # 兼容性处理
                user = client.get_user_by_screen_name(str(target_user))
                if not user: continue

                tweets = user.get_tweets('Tweets', count=3)
                if not tweets or len(tweets) == 0: continue

                newest = tweets[0]
                tweet_id = str(getattr(newest, 'id', ''))
                if not tweet_id: continue

                if last_ids[target_user] is None:
                    last_ids[target_user] = tweet_id
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] 📍 @{target_user} 同步成功")
                    continue

                if tweet_id != last_ids[target_user]:
                    last_ids[target_user] = tweet_id
                    raw_text = getattr(newest, 'text', '') or getattr(newest, 'full_text', '') or "（查看多媒体动态）"

                    print(f"[{datetime.now().strftime('%H:%M:%S')}]🔥 @{target_user} 发布新动态，尝试 AI 总结...")
                    summary = await summarizer.summarize(raw_text)

                    # 确定最终推送内容
                    if "失败" in summary or not summary:
                        final_content = f"------ 【🔥 新动态 - 原文预览】 ------\n{raw_text[:500]}...\n来自: @{target_user}"
                    else:
                        final_content = f"------ 【🔥 新动态 - 原文预览】 ------\n{raw_text[:500]}...\n来自: @{target_user} \n【AI 总结】\n总结:\n{summary}\n"

                    # --- 飞书推送逻辑强化版 ---
                    try:
                        # 增加 timeout 设置，防止无限等待导致飞书推送卡死
                        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as h:
                            payload = {
                                "msg_type": "text",
                                "content": {"text": final_content}
                            }
                            # 明确指定 headers
                            headers = {"Content-Type": "application/json"}
                            resp = await h.post(FEISHU_WEBHOOK_URL, json=payload, headers=headers)

                            if resp.status_code == 200:
                                print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 消息已成功推送至飞书")
                            else:
                                print(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ 飞书推送失败，状态码: {resp.status_code}, 响应: {resp.text}")
                    except Exception as send_err:
                        # 打印具体原因，比如是不是因为代理拦截了飞书的请求
                        print(f"❌ 飞书推送过程发生异常: {send_err}")
                        print(f"❌ 飞书推送过程发生异常: {str(send_err)}")
                else:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] 💤 @{target_user} 扫描结束未发现新动态...", end='\r')

            except Exception as e:
                err_msg = str(e)
                # 自动处理限流
                if "429" in err_msg or "TooManyRequests" in err_msg:
                    print(f"\n[{datetime.now().strftime('%H:%M:%S')}]⚠️ 触发 X 频率限制，进入 15 分钟深度休眠...")
                    await asyncio.sleep(600)
                else:
                    # 记录并跳过 SSL/连接异常
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️ 轮询跳过: {err_msg[:40]}")

            # 保持安全随机频率
            await asyncio.sleep(random.uniform(25, 35))



if __name__ == '__main__':
    asyncio.run(monitor())