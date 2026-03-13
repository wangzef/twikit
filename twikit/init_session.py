import asyncio
from twikit import Client

# 根据你 Clash Verge 截图确认的端口
PROXY = 'http://127.0.0.1:7897'

# --- 请填入你的推特账号信息 ---
USERNAME = '你的用户名'
EMAIL = '你的注册邮箱'
PASSWORD = '你的密码'

async def main():
    # 初始化客户端并配置代理
    client = Client('en-US', proxy=PROXY)

    print("正在尝试登录推特...")

    try:
        # 登录流程
        # auth_info_1 通常是用户名
        # auth_info_2 通常是邮箱或手机号（推特有时会要求二次验证）
        await client.login(
            auth_info_1=USERNAME,
            auth_info_2=EMAIL,
            password=PASSWORD
        )

        # 登录成功后，将状态保存到本地文件
        client.save_cookies('cookies.json')
        print("✅ 登录成功！")
        print("✅ Cookies 已保存至当前目录下的 cookies.json")
        print("💡 以后运行监控脚本时，只需调用 client.load_cookies('cookies.json') 即可。")

    except Exception as e:
        print(f"❌ 登录失败，请检查以下内容：")
        print(f"1. 代理是否开启且端口为 7897")
        print(f"2. 账号密码是否正确")
        print(f"3. 错误详情: {e}")

if __name__ == '__main__':
    asyncio.run(main())