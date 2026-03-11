# QQ Bot API 调用文档 Spec

## Why
根据 `https://github.com/sliverp/qqbot` 代码库，整理调用 QQ Bot 接口的完整步骤和所需材料，形成一份详细的操作文档，帮助开发者快速理解和接入 QQ Bot。

## What Changes
- 创建一份完整的 QQ Bot API 调用文档
- 基于 `sliverp/qqbot` 仓库的 `src/api.ts`, `src/gateway.ts`, `src/types.ts` 等核心文件
- 详细说明认证流程、WebSocket 连接、消息收发等步骤
- 涵盖私聊(C2C)、群聊(Group)、频道(Guild)三种场景

## Impact
- 新增文档文件，不影响现有代码
- 为开发者提供清晰的接入指南

## ADDED Requirements
### Requirement: 文档完整性
The system SHALL provide a comprehensive document covering:

#### Scenario: 前置准备
- **WHEN** 开发者准备接入 QQ Bot
- **THEN** 文档应说明需要：
  - QQ 开放平台账号（访问 https://bot.q.qq.com/）
  - 创建的 QQ Bot 应用（AppID 和 AppSecret）
  - Node.js 18+ 或 Python 3.8+ 环境
  - 必要的依赖包（ws/websockets, httpx/axios 等）

#### Scenario: 认证流程
- **WHEN** 开发者需要获取访问令牌
- **THEN** 文档应说明：
  - Token 获取接口: `POST https://bots.qq.com/app/getAppAccessToken`
  - 请求参数: `appId`, `clientSecret` (JSON 格式)
  - 返回字段: `access_token`, `expires_in`
  - Token 刷新机制（提前 5 分钟刷新，使用 Map 缓存多账号隔离）
  - 请求头: `Authorization: QQBot {access_token}` (注意不是 `Bot`)

#### Scenario: WebSocket 连接
- **WHEN** 开发者建立与 QQ Bot 的长连接
- **THEN** 文档应说明：
  - 获取网关地址: `GET https://api.sgroup.qq.com/gateway` (不是 `/gateway/bot`)
  - 请求头: `Authorization: QQBot {access_token}`
  - WebSocket 连接建立
  - Hello 消息处理（op=10，获取 heartbeat_interval）
  - Identify 身份认证（op=2，包含 token, intents, shard）
  - Resume 断线重连（op=6，包含 session_id, seq）
  - 心跳保活机制（op=1，定期发送 lastSeq）

#### Scenario: Intents 配置
- **WHEN** 配置订阅的事件类型
- **THEN** 文档应说明常用 intents（位运算）：
  - `GUILDS` (1 << 0): 频道变更
  - `GUILD_MEMBERS` (1 << 1): 频道成员变更
  - `GUILD_MESSAGES` (1 << 9): 频道消息（私域）
  - `DIRECT_MESSAGE` (1 << 12): 频道私信
  - `GROUP_AND_C2C` (1 << 25): 群聊和 C2C 私聊（需申请）
  - `INTERACTION` (1 << 26): 交互事件
  - `MESSAGE_AUDIT` (1 << 27): 消息审核
  - `AUDIO_ACTION` (1 << 29): 音频动作
  - `PUBLIC_GUILD_MESSAGES` (1 << 30): 公域频道消息
  - 权限降级策略：完整权限 → 群聊+频道 → 仅频道

#### Scenario: 消息接收
- **WHEN** 用户发送消息
- **THEN** 文档应说明事件类型：
  - `C2C_MESSAGE_CREATE`: C2C 私聊消息
  - `AT_MESSAGE_CREATE`: 频道 @消息
  - `DIRECT_MESSAGE_CREATE`: 频道私信
  - `GROUP_AT_MESSAGE_CREATE`: 群聊 @消息
  - 消息数据结构（id, content, author, timestamp, attachments 等）
  - 附件结构（content_type, url, filename, voice_wav_url 等）

#### Scenario: 消息发送
- **WHEN** 机器人回复消息
- **THEN** 文档应说明接口：
  - C2C 私聊: `POST /v2/users/{openid}/messages`
  - 群聊: `POST /v2/groups/{group_openid}/messages`
  - 频道: `POST /channels/{channel_id}/messages`
  - 请求体字段: `content`, `msg_type`, `msg_seq`, `msg_id`（回复时必须）
  - msg_type: 0=文本, 2=Markdown, 6=输入状态, 7=富媒体
  - 消息序号 msg_seq：0~65535，用于防重复

#### Scenario: 富媒体处理
- **WHEN** 需要发送图片、文件、视频、语音
- **THEN** 文档应说明：
  - 文件上传接口: `POST /v2/users/{openid}/files` 或 `/v2/groups/{group_openid}/files`
  - 文件类型映射: IMAGE=1, VIDEO=2, VOICE=3, FILE=4
  - 上传参数: `file_type`, `url` 或 `file_data` (base64), `srv_send_msg`, `file_name`
  - 返回: `file_uuid`, `file_info`, `ttl`
  - 发送媒体消息: `msg_type=7`, `media: {file_info}`
  - 支持 Base64 Data URL 和公网 URL

#### Scenario: 主动消息发送
- **WHEN** 需要主动推送消息（非回复）
- **THEN** 文档应说明：
  - 与回复消息相同的接口，但不传 `msg_id`
  - 目标地址格式: `qqbot:c2c:{openid}`, `qqbot:group:{groupid}`, `qqbot:channel:{channelid}`
  - 每个机器人有自己的 OpenID 集合，不能混用

#### Scenario: 错误处理与重连
- **WHEN** 连接异常或收到错误码
- **THEN** 文档应说明：
  - WebSocket 关闭码：
    - 4004: Token 无效，需刷新
    - 4006: 会话失效，需重新 identify
    - 4007: Resume 时 seq 无效
    - 4008: 限流断开，等待 60 秒后重连
    - 4009: 会话超时
    - 4914: 机器人已下架
    - 4915: 机器人已封禁
  - 指数退避重连策略
  - Session 持久化（session_id, lastSeq）

#### Scenario: 语音处理
- **WHEN** 处理语音消息或发送语音
- **THEN** 文档应说明：
  - 入站语音：SILK 格式，可转换为 WAV 进行 STT
  - QQ 提供 `voice_wav_url` 时可直接下载 WAV
  - 出站语音：必须转换为 SILK 格式（QQ Bot API 只支持 SILK）
  - 支持格式: .silk, .slk, .slac, .amr, .wav, .mp3, .ogg, .pcm

#### Scenario: Markdown 支持
- **WHEN** 发送 Markdown 格式消息
- **THEN** 文档应说明：
  - 需要机器人具备 Markdown 权限
  - msg_type=2
  - 内容格式: `{markdown: {content: "..."}}`
  - 图片格式: `![#宽px #高px](url)`
