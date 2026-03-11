# QQ Bot API 调用指南

> 本文档基于 [sliverp/qqbot](https://github.com/sliverp/qqbot) 代码库整理，详细介绍如何调用 QQ Bot 接口。

## 目录

- [1. 前置准备](#1-前置准备)
- [2. 认证流程](#2-认证流程)
- [3. WebSocket 连接](#3-websocket-连接)
- [4. Intents 配置](#4-intents-配置)
- [5. 消息接收](#5-消息接收)
- [6. 消息发送](#6-消息发送)
- [7. 富媒体处理](#7-富媒体处理)
- [8. 主动消息发送](#8-主动消息发送)
- [9. 错误处理与重连](#9-错误处理与重连)
- [10. 语音处理](#10-语音处理)
- [11. Markdown 支持](#11-markdown-支持)
- [12. 完整代码示例](#12-完整代码示例)

---

## 1. 前置准备

### 1.1 注册 QQ 开放平台账号

1. 访问 [QQ 开放平台](https://bot.q.qq.com/)
2. 使用手机 QQ 扫码登录/注册
3. 完成实名认证

### 1.2 创建 QQ Bot

1. 进入「QQ 机器人」页面
2. 点击「创建机器人」
3. 填写机器人名称和介绍
4. **保存 AppID 和 AppSecret**（AppSecret 只显示一次，务必保存）

### 1.3 环境要求

- **Node.js**: 18+ 或 **Python**: 3.8+
- **依赖包**:
  - Node.js: `ws`, `node-fetch` 或 `axios`
  - Python: `websockets`, `httpx`, `aiohttp`

### 1.4 安装依赖

```bash
# Node.js
npm install ws node-fetch

# Python
pip install websockets httpx
```

---

## 2. 认证流程

### 2.1 获取 Access Token

**接口**: `POST https://bots.qq.com/app/getAppAccessToken`

**请求头**:
```
Content-Type: application/json
```

**请求体**:
```json
{
  "appId": "你的AppID",
  "clientSecret": "你的AppSecret"
}
```

**响应**:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "expires_in": 7200
}
```

### 2.2 Token 缓存机制

- Token 有效期通常为 7200 秒（2小时）
- 建议提前 5 分钟刷新（在 expires_in - 300 秒时刷新）
- 多账号场景使用 Map 缓存，按 `appId` 隔离
- 使用 singleflight 模式避免并发刷新冲突

### 2.3 API 请求头

所有 API 请求都需要在 Header 中携带 Token：

```
Authorization: QQBot {access_token}
```

> ⚠️ 注意：是 `QQBot` 不是 `Bot`

---

## 3. WebSocket 连接

### 3.1 获取网关地址

**接口**: `GET https://api.sgroup.qq.com/gateway`

**请求头**:
```
Authorization: QQBot {access_token}
```

**响应**:
```json
{
  "url": "wss://api.sgroup.qq.com/websocket/xxx"
}
```

### 3.2 建立 WebSocket 连接

```javascript
// Node.js
const WebSocket = require('ws');
const ws = new WebSocket(gatewayUrl);
```

```python
# Python
import websockets
ws = await websockets.connect(gatewayUrl)
```

### 3.3 WebSocket 消息类型 (Opcode)

| Opcode | 名称 | 说明 |
|--------|------|------|
| 0 | Dispatch | 服务端推送消息 |
| 1 | Heartbeat | 心跳 |
| 2 | Identify | 身份认证 |
| 6 | Resume | 恢复连接 |
| 7 | Reconnect | 服务端要求重连 |
| 9 | Invalid Session | 会话无效 |
| 10 | Hello | 连接成功，包含心跳间隔 |
| 11 | Heartbeat ACK | 心跳确认 |

### 3.4 Hello 消息 (op=10)

连接成功后，服务端发送：

```json
{
  "op": 10,
  "d": {
    "heartbeat_interval": 41250
  }
}
```

### 3.5 Identify 认证 (op=2)

收到 Hello 后发送：

```json
{
  "op": 2,
  "d": {
    "token": "QQBot {access_token}",
    "intents": 1073808384,
    "shard": [0, 1]
  }
}
```

- `intents`: 订阅的事件类型（位运算组合）
- `shard`: 分片信息 `[当前分片, 总分片数]`

### 3.6 Resume 断线重连 (op=6)

如果已有 `session_id` 和 `seq`，可以恢复会话：

```json
{
  "op": 6,
  "d": {
    "token": "QQBot {access_token}",
    "session_id": "xxx",
    "seq": 123
  }
}
```

### 3.7 心跳保活 (op=1)

按 `heartbeat_interval` 定期发送：

```json
{
  "op": 1,
  "d": 123
}
```

- `d`: 上次收到的消息序号 `s`，如果没有则为 `null`

---

## 4. Intents 配置

### 4.1 Intents 位运算值

```javascript
const INTENTS = {
  GUILDS: 1 << 0,                    // 频道变更
  GUILD_MEMBERS: 1 << 1,             // 频道成员变更
  GUILD_MESSAGES: 1 << 9,            // 频道消息（私域）
  DIRECT_MESSAGE: 1 << 12,           // 频道私信
  GROUP_AND_C2C: 1 << 25,            // 群聊和 C2C 私聊（需申请）
  INTERACTION: 1 << 26,              // 交互事件
  MESSAGE_AUDIT: 1 << 27,            // 消息审核
  AUDIO_ACTION: 1 << 29,             // 音频动作
  PUBLIC_GUILD_MESSAGES: 1 << 30,    // 公域频道消息
};
```

### 4.2 常用 Intents 组合

```javascript
// 完整权限（群聊 + 私信 + 频道）
const FULL_INTENTS = INTENTS.PUBLIC_GUILD_MESSAGES 
                   | INTENTS.DIRECT_MESSAGE 
                   | INTENTS.GROUP_AND_C2C;
// = 1073808384

// 群聊 + 频道（无私信）
const GROUP_CHANNEL_INTENTS = INTENTS.PUBLIC_GUILD_MESSAGES 
                            | INTENTS.GROUP_AND_C2C;
// = 33554434

// 仅频道（基础权限）
const CHANNEL_ONLY_INTENTS = INTENTS.PUBLIC_GUILD_MESSAGES 
                           | INTENTS.GUILD_MEMBERS;
// = 1073741825
```

### 4.3 权限降级策略

如果高级权限未申请，可以自动降级：

1. **Level 0**: 完整权限（群聊+私信+频道）
2. **Level 1**: 群聊+频道（无私信）
3. **Level 2**: 仅频道消息

当收到 `Invalid Session` (op=9) 时，尝试降级到下一级权限。

---

## 5. 消息接收

### 5.1 事件类型

| 事件名 | 说明 | 场景 |
|--------|------|------|
| `C2C_MESSAGE_CREATE` | C2C 私聊消息 | 私聊 |
| `AT_MESSAGE_CREATE` | 频道 @消息 | 频道 |
| `DIRECT_MESSAGE_CREATE` | 频道私信 | 频道私信 |
| `GROUP_AT_MESSAGE_CREATE` | 群聊 @消息 | 群聊 |
| `READY` | 连接就绪 | - |
| `RESUMED` | 会话恢复 | - |

### 5.2 C2C 消息事件

```json
{
  "op": 0,
  "t": "C2C_MESSAGE_CREATE",
  "s": 123,
  "d": {
    "id": "消息ID",
    "content": "消息内容",
    "timestamp": "2024-01-01T00:00:00+08:00",
    "author": {
      "id": "用户ID",
      "union_openid": "统一OpenID",
      "user_openid": "用户OpenID"
    },
    "attachments": [
      {
        "content_type": "image/png",
        "filename": "image.png",
        "url": "https://...",
        "voice_wav_url": "https://..."
      }
    ]
  }
}
```

### 5.3 群聊消息事件

```json
{
  "op": 0,
  "t": "GROUP_AT_MESSAGE_CREATE",
  "s": 124,
  "d": {
    "id": "消息ID",
    "content": "@机器人 消息内容",
    "timestamp": "2024-01-01T00:00:00+08:00",
    "group_id": "群组ID",
    "group_openid": "群组OpenID",
    "author": {
      "id": "用户ID",
      "member_openid": "成员OpenID"
    },
    "attachments": []
  }
}
```

### 5.4 频道消息事件

```json
{
  "op": 0,
  "t": "AT_MESSAGE_CREATE",
  "s": 125,
  "d": {
    "id": "消息ID",
    "channel_id": "频道ID",
    "guild_id": "服务器ID",
    "content": "@机器人 消息内容",
    "timestamp": "2024-01-01T00:00:00+08:00",
    "author": {
      "id": "用户ID",
      "username": "用户名",
      "bot": false
    },
    "member": {
      "nick": "昵称",
      "joined_at": "2024-01-01T00:00:00+08:00"
    }
  }
}
```

### 5.5 附件结构

```typescript
interface MessageAttachment {
  content_type: string;   // 如 "image/png", "audio/silk"
  filename?: string;      // 文件名
  height?: number;        // 图片高度
  width?: number;         // 图片宽度
  size?: number;          // 文件大小
  url: string;            // 文件 URL
  voice_wav_url?: string; // 语音 WAV 格式直链（优先使用）
}
```

---

## 6. 消息发送

### 6.1 接口列表

| 场景 | 接口 | 方法 |
|------|------|------|
| C2C 私聊 | `/v2/users/{openid}/messages` | POST |
| 群聊 | `/v2/groups/{group_openid}/messages` | POST |
| 频道 | `/channels/{channel_id}/messages` | POST |

**Base URL**: `https://api.sgroup.qq.com`

### 6.2 请求体字段

```json
{
  "content": "消息内容",
  "msg_type": 0,
  "msg_seq": 1,
  "msg_id": "被回复的消息ID"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `content` | string | 是 | 消息内容 |
| `msg_type` | number | 是 | 消息类型 |
| `msg_seq` | number | 是 | 消息序号 0~65535 |
| `msg_id` | string | 否 | 回复时必填 |

### 6.3 消息类型 (msg_type)

| 值 | 类型 | 说明 |
|----|------|------|
| 0 | 文本 | 普通文本消息 |
| 2 | Markdown | Markdown 格式消息 |
| 6 | 输入状态 | "对方正在输入..." |
| 7 | 富媒体 | 图片/视频/语音/文件 |

### 6.4 消息序号 (msg_seq)

- 范围: 0 ~ 65535
- 同一 `msg_id` 的回复需要使用不同的 `msg_seq`
- 生成方法：

```javascript
function getNextMsgSeq(msgId) {
  const timePart = Date.now() % 100000000;
  const random = Math.floor(Math.random() * 65536);
  return (timePart ^ random) % 65536;
}
```

### 6.5 发送文本消息示例

```javascript
// C2C 私聊
await apiRequest(accessToken, 'POST', `/v2/users/${openid}/messages`, {
  content: '你好！',
  msg_type: 0,
  msg_seq: getNextMsgSeq(msgId),
  msg_id: msgId  // 回复时必填
});

// 群聊
await apiRequest(accessToken, 'POST', `/v2/groups/${groupOpenid}/messages`, {
  content: '大家好！',
  msg_type: 0,
  msg_seq: getNextMsgSeq(msgId),
  msg_id: msgId
});

// 频道
await apiRequest(accessToken, 'POST', `/channels/${channelId}/messages`, {
  content: '频道消息',
  msg_id: msgId
});
```

### 6.6 发送输入状态

```javascript
await apiRequest(accessToken, 'POST', `/v2/users/${openid}/messages`, {
  msg_type: 6,
  input_notify: {
    input_type: 1,
    input_second: 60
  },
  msg_seq: getNextMsgSeq(msgId),
  msg_id: msgId
});
```

---

## 7. 富媒体处理

### 7.1 文件上传接口

**C2C 私聊**: `POST /v2/users/{openid}/files`

**群聊**: `POST /v2/groups/{group_openid}/files`

### 7.2 文件类型映射

| 值 | 常量 | 说明 |
|----|------|------|
| 1 | IMAGE | 图片 |
| 2 | VIDEO | 视频 |
| 3 | VOICE | 语音 |
| 4 | FILE | 文件 |

### 7.3 上传请求体

使用 URL：
```json
{
  "file_type": 1,
  "url": "https://example.com/image.png",
  "srv_send_msg": false
}
```

使用 Base64：
```json
{
  "file_type": 1,
  "file_data": "iVBORw0KGgoAAAANSUhEUgAA...",
  "srv_send_msg": false
}
```

发送文件时（file_type=4）：
```json
{
  "file_type": 4,
  "file_data": "base64...",
  "file_name": "document.pdf",
  "srv_send_msg": false
}
```

### 7.4 上传响应

```json
{
  "file_uuid": "文件UUID",
  "file_info": "文件信息（用于发送）",
  "ttl": 86400
}
```

### 7.5 发送富媒体消息

```javascript
// 1. 上传文件获取 file_info
const uploadRes = await apiRequest(accessToken, 'POST', 
  `/v2/users/${openid}/files`, {
    file_type: 1,  // 图片
    url: 'https://example.com/image.png',
    srv_send_msg: false
  });

// 2. 发送媒体消息
await apiRequest(accessToken, 'POST', `/v2/users/${openid}/messages`, {
  msg_type: 7,
  media: {
    file_info: uploadRes.file_info
  },
  msg_seq: getNextMsgSeq(msgId),
  msg_id: msgId
});
```

### 7.6 支持的数据格式

- **公网 URL**: `https://example.com/image.png`
- **Base64 Data URL**: `data:image/png;base64,iVBORw0KGgo...`
- **本地文件**: 读取为 Base64 后上传

---

## 8. 主动消息发送

### 8.1 与回复消息的区别

主动消息不需要 `msg_id`，其他参数相同：

```javascript
// 主动消息（无 msg_id）
await apiRequest(accessToken, 'POST', `/v2/users/${openid}/messages`, {
  content: '主动推送的消息',
  msg_type: 0,
  msg_seq: 1
});
```

### 8.2 目标地址格式

| 场景 | 格式 | 示例 |
|------|------|------|
| C2C 私聊 | `qqbot:c2c:{openid}` | `qqbot:c2c:207A5B8339D01F6582911C014668B77B` |
| 群聊 | `qqbot:group:{groupid}` | `qqbot:group:ABC123...` |
| 频道 | `qqbot:channel:{channelid}` | `qqbot:channel:DEF456...` |

### 8.3 OpenID 隔离

**重要**: 每个机器人有自己的 OpenID 集合

- Bot A 收到的用户 OpenID 不能用于 Bot B 发送消息
- 混用会导致 500 错误
- 必须使用接收消息时对应的机器人账号回复

---

## 9. 错误处理与重连

### 9.1 WebSocket 关闭码

| 关闭码 | 说明 | 处理建议 |
|--------|------|----------|
| 1000 | 正常关闭 | 无需处理 |
| 4004 | Token 无效 | 刷新 Token 后重连 |
| 4006 | 会话失效 | 清除 session，重新 identify |
| 4007 | Resume 时 seq 无效 | 清除 session，重新 identify |
| 4008 | 限流断开 | 等待 60 秒后重连 |
| 4009 | 会话超时 | 清除 session，重新 identify |
| 4914 | 机器人已下架 | 停止重连，联系平台 |
| 4915 | 机器人已封禁 | 停止重连，联系平台 |

### 9.2 重连策略

```javascript
const RECONNECT_DELAYS = [1000, 2000, 5000, 10000, 30000, 60000];

function getReconnectDelay(attempt) {
  const idx = Math.min(attempt, RECONNECT_DELAYS.length - 1);
  return RECONNECT_DELAYS[idx];
}
```

### 9.3 Session 持久化

保存以下字段用于断线恢复：

```typescript
interface SessionState {
  sessionId: string;      // 会话 ID
  lastSeq: number;        // 最后消息序号
  lastConnectedAt: number;
  intentLevelIndex: number;
  accountId: string;
  appId: string;
}
```

恢复时：
1. 如果 `sessionId` 和 `lastSeq` 存在，发送 Resume (op=6)
2. 如果 Resume 失败，清除 session，发送 Identify (op=2)

---

## 10. 语音处理

### 10.1 入站语音处理

1. **优先使用 `voice_wav_url`**（如果存在）
2. 否则下载 SILK 文件，转换为 WAV
3. 使用 STT 服务转录为文本

### 10.2 出站语音发送

QQ Bot API **只支持 SILK 格式**，需要转换：

```javascript
// 1. 将音频文件转换为 SILK Base64
const silkBase64 = await audioFileToSilkBase64('/path/to/audio.wav');

// 2. 上传语音
const uploadRes = await apiRequest(accessToken, 'POST', 
  `/v2/users/${openid}/files`, {
    file_type: 3,  // VOICE
    file_data: silkBase64,
    srv_send_msg: false
  });

// 3. 发送语音消息
await apiRequest(accessToken, 'POST', `/v2/users/${openid}/messages`, {
  msg_type: 7,
  media: { file_info: uploadRes.file_info },
  msg_seq: getNextMsgSeq(msgId),
  msg_id: msgId
});
```

### 10.3 支持的音频格式

- `.silk`, `.slk`, `.slac` - QQ 原生格式
- `.amr` - AMR 格式
- `.wav`, `.mp3`, `.ogg`, `.pcm` - 需要转换为 SILK

---

## 11. Markdown 支持

### 11.1 启用条件

- 机器人需要具备 Markdown 权限
- 在 Identify 时不需要特殊设置
- 发送时设置 `msg_type: 2`

### 11.2 Markdown 消息格式

```javascript
await apiRequest(accessToken, 'POST', `/v2/users/${openid}/messages`, {
  msg_type: 2,
  markdown: {
    content: '# 标题\n\n**粗体** 和 *斜体*'
  },
  msg_seq: getNextMsgSeq(msgId),
  msg_id: msgId
});
```

### 11.3 Markdown 图片格式

QQ Bot 支持特殊图片格式：

```markdown
![#800px #600px](https://example.com/image.png)
```

- `#宽px` - 指定宽度
- `#高px` - 指定高度

---

## 12. 完整代码示例

### 12.1 Python 完整示例

```python
import asyncio
import json
import base64
import websockets
import httpx
from typing import Optional, Dict, Any

API_BASE = "https://api.sgroup.qq.com"
TOKEN_URL = "https://bots.qq.com/app/getAppAccessToken"

class QQBotClient:
    def __init__(self, app_id: str, client_secret: str):
        self.app_id = app_id
        self.client_secret = client_secret
        self.access_token: Optional[str] = None
        self.token_expires_at = 0
        self.ws = None
        self.session_id: Optional[str] = None
        self.last_seq: Optional[int] = None
        self.heartbeat_interval = 0
        self.http_client = httpx.AsyncClient(timeout=30.0)
    
    async def get_access_token(self) -> str:
        """获取 Access Token（带缓存）"""
        if self.access_token and self.token_expires_at > asyncio.get_event_loop().time():
            return self.access_token
        
        print("Refreshing access token...")
        response = await self.http_client.post(
            TOKEN_URL,
            json={"appId": self.app_id, "clientSecret": self.client_secret}
        )
        response.raise_for_status()
        data = response.json()
        
        self.access_token = data["access_token"]
        expires_in = data.get("expires_in", 7200)
        self.token_expires_at = asyncio.get_event_loop().time() + expires_in - 300
        
        print(f"Token refreshed, expires in {expires_in}s")
        return self.access_token
    
    async def get_gateway_url(self) -> str:
        """获取 WebSocket 网关地址"""
        token = await self.get_access_token()
        response = await self.http_client.get(
            f"{API_BASE}/gateway",
            headers={"Authorization": f"QQBot {token}"}
        )
        response.raise_for_status()
        return response.json()["url"]
    
    async def api_request(self, method: str, path: str, body: Dict = None) -> Dict:
        """发送 API 请求"""
        token = await self.get_access_token()
        url = f"{API_BASE}{path}"
        headers = {
            "Authorization": f"QQBot {token}",
            "Content-Type": "application/json"
        }
        
        response = await self.http_client.request(
            method, url, headers=headers, json=body
        )
        response.raise_for_status()
        return response.json() if response.text else {}
    
    def get_msg_seq(self, msg_id: str) -> int:
        """生成消息序号"""
        import time
        import random
        time_part = int(time.time() * 1000) % 100000000
        rand = random.randint(0, 65535)
        return (time_part ^ rand) % 65536
    
    async def send_text_message(self, openid: str, content: str, msg_id: str = None):
        """发送文本消息"""
        body = {
            "content": content,
            "msg_type": 0,
            "msg_seq": self.get_msg_seq(msg_id or "")
        }
        if msg_id:
            body["msg_id"] = msg_id
        
        return await self.api_request(
            "POST", f"/v2/users/{openid}/messages", body
        )
    
    async def upload_media(self, openid: str, file_type: int, 
                          url: str = None, file_data: str = None) -> Dict:
        """上传媒体文件"""
        body = {"file_type": file_type, "srv_send_msg": False}
        if url:
            body["url"] = url
        elif file_data:
            body["file_data"] = file_data
        
        return await self.api_request(
            "POST", f"/v2/users/{openid}/files", body
        )
    
    async def send_image(self, openid: str, image_url: str, msg_id: str = None):
        """发送图片"""
        # 上传图片
        upload_res = await self.upload_media(openid, 1, url=image_url)
        
        # 发送媒体消息
        body = {
            "msg_type": 7,
            "media": {"file_info": upload_res["file_info"]},
            "msg_seq": self.get_msg_seq(msg_id or "")
        }
        if msg_id:
            body["msg_id"] = msg_id
        
        return await self.api_request(
            "POST", f"/v2/users/{openid}/messages", body
        )
    
    async def handle_message(self, payload: Dict):
        """处理收到的消息"""
        op = payload.get("op")
        t = payload.get("t")
        d = payload.get("d")
        s = payload.get("s")
        
        if s:
            self.last_seq = s
        
        if op == 10:  # Hello
            self.heartbeat_interval = d["heartbeat_interval"]
            await self.identify()
            asyncio.create_task(self.heartbeat_loop())
        
        elif op == 0:  # Dispatch
            if t == "READY":
                self.session_id = d["session_id"]
                print(f"Ready! Session: {self.session_id}")
            
            elif t == "C2C_MESSAGE_CREATE":
                await self.handle_c2c_message(d)
            
            elif t == "GROUP_AT_MESSAGE_CREATE":
                await self.handle_group_message(d)
    
    async def identify(self):
        """发送 Identify"""
        token = await self.get_access_token()
        intents = (1 << 25) | (1 << 30)  # GROUP_AND_C2C | PUBLIC_GUILD_MESSAGES
        
        await self.ws.send(json.dumps({
            "op": 2,
            "d": {
                "token": f"QQBot {token}",
                "intents": intents,
                "shard": [0, 1]
            }
        }))
        print("Identify sent")
    
    async def heartbeat_loop(self):
        """心跳循环"""
        while True:
            await asyncio.sleep(self.heartbeat_interval / 1000)
            if self.ws and self.ws.open:
                await self.ws.send(json.dumps({
                    "op": 1,
                    "d": self.last_seq
                }))
                print("Heartbeat sent")
    
    async def handle_c2c_message(self, data: Dict):
        """处理 C2C 消息"""
        user_id = data["author"]["user_openid"]
        content = data["content"].strip()
        msg_id = data["id"]
        
        print(f"C2C Message from {user_id}: {content}")
        
        # 回复消息
        await self.send_text_message(user_id, f"收到: {content}", msg_id)
    
    async def handle_group_message(self, data: Dict):
        """处理群聊消息"""
        group_id = data["group_openid"]
        user_id = data["author"]["member_openid"]
        content = data["content"].strip()
        msg_id = data["id"]
        
        print(f"Group Message from {user_id} in {group_id}: {content}")
    
    async def start(self):
        """启动 Bot"""
        while True:
            try:
                gateway_url = await self.get_gateway_url()
                print(f"Connecting to {gateway_url}")
                
                async with websockets.connect(gateway_url) as ws:
                    self.ws = ws
                    print("WebSocket connected")
                    
                    async for message in ws:
                        payload = json.loads(message)
                        await self.handle_message(payload)
            
            except Exception as e:
                print(f"Error: {e}")
                await asyncio.sleep(5)


# 使用示例
async def main():
    client = QQBotClient(
        app_id="你的AppID",
        client_secret="你的AppSecret"
    )
    await client.start()

if __name__ == "__main__":
    asyncio.run(main())
```

### 12.2 Node.js 完整示例

```javascript
const WebSocket = require('ws');

const API_BASE = "https://api.sgroup.qq.com";
const TOKEN_URL = "https://bots.qq.com/app/getAppAccessToken";

class QQBotClient {
  constructor(appId, clientSecret) {
    this.appId = appId;
    this.clientSecret = clientSecret;
    this.accessToken = null;
    this.tokenExpiresAt = 0;
    this.ws = null;
    this.sessionId = null;
    this.lastSeq = null;
    this.heartbeatInterval = 0;
  }

  async getAccessToken() {
    if (this.accessToken && Date.now() < this.tokenExpiresAt) {
      return this.accessToken;
    }

    console.log("Refreshing access token...");
    const response = await fetch(TOKEN_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        appId: this.appId,
        clientSecret: this.clientSecret
      })
    });

    const data = await response.json();
    this.accessToken = data.access_token;
    const expiresIn = data.expires_in || 7200;
    this.tokenExpiresAt = Date.now() + expiresIn * 1000 - 300000;

    console.log(`Token refreshed, expires in ${expiresIn}s`);
    return this.accessToken;
  }

  async getGatewayUrl() {
    const token = await this.getAccessToken();
    const response = await fetch(`${API_BASE}/gateway`, {
      headers: { "Authorization": `QQBot ${token}` }
    });
    const data = await response.json();
    return data.url;
  }

  async apiRequest(method, path, body = null) {
    const token = await this.getAccessToken();
    const url = `${API_BASE}${path}`;
    const options = {
      method,
      headers: {
        "Authorization": `QQBot ${token}`,
        "Content-Type": "application/json"
      }
    };
    if (body) options.body = JSON.stringify(body);

    const response = await fetch(url, options);
    return response.json();
  }

  getMsgSeq(msgId) {
    const timePart = Date.now() % 100000000;
    const random = Math.floor(Math.random() * 65536);
    return (timePart ^ random) % 65536;
  }

  async sendTextMessage(openid, content, msgId = null) {
    const body = {
      content,
      msg_type: 0,
      msg_seq: this.getMsgSeq(msgId)
    };
    if (msgId) body.msg_id = msgId;

    return this.apiRequest("POST", `/v2/users/${openid}/messages`, body);
  }

  async start() {
    while (true) {
      try {
        const gatewayUrl = await this.getGatewayUrl();
        console.log(`Connecting to ${gatewayUrl}`);

        this.ws = new WebSocket(gatewayUrl);

        this.ws.on("open", () => {
          console.log("WebSocket connected");
        });

        this.ws.on("message", async (data) => {
          const payload = JSON.parse(data);
          await this.handleMessage(payload);
        });

        this.ws.on("close", (code) => {
          console.log(`WebSocket closed: ${code}`);
        });

        this.ws.on("error", (err) => {
          console.error("WebSocket error:", err);
        });

        // 保持运行
        await new Promise((resolve) => {
          this.ws.on("close", resolve);
        });

      } catch (err) {
        console.error("Error:", err);
        await new Promise(r => setTimeout(r, 5000));
      }
    }
  }

  async handleMessage(payload) {
    const { op, t, d, s } = payload;

    if (s) this.lastSeq = s;

    switch (op) {
      case 10: // Hello
        this.heartbeatInterval = d.heartbeat_interval;
        await this.identify();
        this.startHeartbeat();
        break;

      case 0: // Dispatch
        if (t === "READY") {
          this.sessionId = d.session_id;
          console.log(`Ready! Session: ${this.sessionId}`);
        } else if (t === "C2C_MESSAGE_CREATE") {
          await this.handleC2CMessage(d);
        } else if (t === "GROUP_AT_MESSAGE_CREATE") {
          await this.handleGroupMessage(d);
        }
        break;
    }
  }

  async identify() {
    const token = await this.getAccessToken();
    const intents = (1 << 25) | (1 << 30); // GROUP_AND_C2C | PUBLIC_GUILD_MESSAGES

    this.ws.send(JSON.stringify({
      op: 2,
      d: {
        token: `QQBot ${token}`,
        intents,
        shard: [0, 1]
      }
    }));
    console.log("Identify sent");
  }

  startHeartbeat() {
    setInterval(() => {
      if (this.ws && this.ws.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify({
          op: 1,
          d: this.lastSeq
        }));
        console.log("Heartbeat sent");
      }
    }, this.heartbeatInterval);
  }

  async handleC2CMessage(data) {
    const userId = data.author.user_openid;
    const content = data.content.trim();
    const msgId = data.id;

    console.log(`C2C Message from ${userId}: ${content}`);

    // 回复消息
    await this.sendTextMessage(userId, `收到: ${content}`, msgId);
  }

  async handleGroupMessage(data) {
    const groupId = data.group_openid;
    const userId = data.author.member_openid;
    const content = data.content.trim();

    console.log(`Group Message from ${userId} in ${groupId}: ${content}`);
  }
}

// 使用示例
const client = new QQBotClient("你的AppID", "你的AppSecret");
client.start().catch(console.error);
```

---

## 附录

### A. 相关链接

- [QQ 开放平台](https://bot.q.qq.com/)
- [QQ Bot 开发文档](https://bot.q.qq.com/wiki/)
- [sliverp/qqbot GitHub](https://github.com/sliverp/qqbot)

### B. 常用工具

- **OpenID 格式**: 32位十六进制字符串，如 `207A5B8339D01F6582911C014668B77B`
- **UUID 格式**: 带连字符，如 `207A5B83-39D0-1F65-8291-1C014668B77B`
- **时间格式**: ISO 8601，如 `2024-01-01T00:00:00+08:00`
