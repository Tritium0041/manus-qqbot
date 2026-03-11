# Manus QQBot Standalone

这是一个独立运行的 Python 程序，用于将 [Manus AI](https://manus.im/) 平台接入 QQ 机器人。它不依赖任何外部框架（如 OpenClaw），可以直接运行，支持私聊、群聊和频道内的多轮对话，并能处理文本、图片、文件等多种消息类型。

## 功能特性

- **完整的 Manus API 集成**: 利用 Manus 的多模态和 Agent 能力进行智能回复。
- **多场景支持**: 可在私聊、群聊和频道中与用户互动。
- **多轮对话**: 为每个用户维护独立的对话上下文，实现流畅的多轮交流。
- **富媒体处理**: 能够接收用户发送的图片和文件，并能发送由 Manus 生成的图片、文件、语音等多媒体内容。
- **独立运行**: 无需复杂配置，不依赖 qqbot 项目或其他框架，方便快速部署。
- **异步架构**: 基于 `asyncio`, `websockets`, 和 `httpx` 构建，性能高，资源占用少。

## 环境要求

- Python 3.8+
- 一个 QQ 机器人账号，并获取其 **AppID** 和 **AppSecret**。你可以在 [QQ 开放平台](https://bot.q.qq.com/) 创建和管理你的机器人。
- 一个 **Manus API Key**。你可以在 [Manus 官网](https://manus.im/) 获取。

## 安装与配置

1.  **克隆或下载项目:**

    ```bash
    git clone <your_repository_url>
    cd manus_qqbot_standalone
    ```

2.  **安装依赖:**

    ```bash
    pip install -r requirements.txt
    ```

3.  **配置环境变量:**

    在项目根目录下创建一个名为 `.env` 的文件，并填入你的凭证。你可以参考 `.env.example` 文件：

    ```env
    QQBOT_APP_ID="你的QQ机器人AppID"
    QQBOT_APP_SECRET="你的QQ机器人AppSecret"
    MANUS_API_KEY="你的Manus API Key"
    ```

## 运行

完成配置后，直接运行主程序即可启动机器人：

```bash
python -m manus_qqbot
```

程序启动后，你将看到类似以下的日志输出，表示机器人已成功连接并开始监听消息：

```
Starting Manus QQBot...
Refreshing access token...
Access token refreshed.
WebSocket connection established.
Identify payload sent.
```

现在，你可以在 QQ 中与你的机器人进行互动了。

## 项目结构

```
manus_qqbot_standalone/
├── manus_qqbot/
│   ├── __main__.py       # 主程序入口
│   ├── config.py         # 配置加载
│   ├── manus_client.py   # Manus API 客户端
│   ├── qqbot_client.py   # QQ Bot WebSocket 和 API 客户端
│   └── session_manager.py# 对话会话管理器
├── .env.example          # 环境变量示例
├── README.md             # 项目说明
└── requirements.txt      # Python 依赖
```

## 工作流程

1.  **启动**: `__main__.py` 加载配置并初始化 `QQBotClient` 和 `ManusClient`。
2.  **认证与连接**: `QQBotClient` 首先获取 QQ Bot API 的 `access_token`，然后获取 WebSocket 网关地址并建立连接。
3.  **心跳与识别**: 连接成功后，程序会发送 `IDENTIFY` 载荷进行身份验证，并启动周期性的心跳任务以保持连接。
4.  **消息接收**: 当用户发送消息（私聊、@机器人或群聊）时，`QQBotClient` 会接收到相应的事件。
5.  **内容处理**: `QQBotClient` 将消息内容（包括文本和附件）传递给 `ManusClient`。
6.  **Manus API 调用**: `ManusClient` 负责处理文件上传（如果需要），然后调用 Manus 的 `/responses/create` 接口，并轮询获取结果。
7.  **响应格式化**: `ManusClient` 将 Manus 返回的复杂结果格式化为包含文本和多媒体链接的结构化字典。
8.  **消息发送**: `QQBotClient` 接收到格式化后的响应，通过 QQ Bot 的 HTTP API 将文本和媒体内容分别发送给用户。

## 注意事项

- **会话管理**: 当前的 `SessionManager` 是基于内存的，意味着如果程序重启，所有的对话历史都会丢失。在生产环境中，建议将其替换为持久化存储方案，如 Redis 或数据库。
- **API 权限**: 请确保你的 QQ 机器人在开放平台申请了必要的 API 权限，特别是私域机器人的 `GUILD_MESSAGES` (公域)、`GROUP_AT_MESSAGE_CREATE` (群聊) 和 `C2C_MESSAGE_CREATE` (私聊) 权限。

