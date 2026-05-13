from zai import ZhipuAiClient

def main():
    # ====================== 这里填你的 API Key ======================
    client = ZhipuAiClient(api_key="c36d7dd3df274b41a149a34321fbbcc8.9twoVpOihMcc5ZQS")
    # ===============================================================

    print("欢迎使用 Z.ai 聊天机器人！输入 'quit' 退出。")

    # 对话历史
    conversation = [
        {"role": "system", "content": "你是一个友好的 AI 助手"}
    ]

    while True:
        # 获取用户输入
        user_input = input("您: ")

        if user_input.lower() == 'quit':
            break

        try:
            # 添加用户消息
            conversation.append({"role": "user", "content": user_input})

            # 创建聊天请求
            response = client.chat.completions.create(
                model="glm-5.1",        # 模型
                messages=conversation,
                temperature=0.7,
                max_tokens=1000
            )

            # 获取 AI 回复
            ai_response = response.choices[0].message.content
            print(f"AI: {ai_response}")

            # 添加 AI 回复到对话历史
            conversation.append({"role": "assistant", "content": ai_response})

        except Exception as e:
            print(f"发生错误: {e}")

    print("再见！")

if __name__ == "__main__":
    main()