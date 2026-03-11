# Checklist

- [x] 文档包含前置准备章节（QQ 开放平台账号申请、AppID/AppSecret 获取步骤、环境要求）
- [x] 文档包含认证流程章节（Token 获取接口 URL、请求参数、响应字段、Token 缓存机制、singleflight 并发安全）
- [x] 文档包含 WebSocket 连接章节（网关地址获取、连接建立、Hello 消息 op=10、Identify op=2、Resume op=6、心跳 op=1）
- [x] 文档包含 Intents 配置章节（所有 intents 位运算值、权限降级策略：完整→群聊+频道→仅频道）
- [x] 文档包含消息接收章节（C2C_MESSAGE_CREATE、AT_MESSAGE_CREATE、DIRECT_MESSAGE_CREATE、GROUP_AT_MESSAGE_CREATE 事件类型、消息数据结构、附件结构）
- [x] 文档包含消息发送章节（C2C/群聊/频道接口 URL、msg_type: 0=文本/2=Markdown/6=输入状态/7=富媒体、msg_seq 生成方法）
- [x] 文档包含富媒体处理章节（文件上传接口、file_type 映射: 1=IMAGE/2=VIDEO/3=VOICE/4=FILE、上传参数、返回字段、媒体消息发送流程）
- [x] 文档包含主动消息发送章节（目标地址格式 qqbot:c2c:/group:/channel:、OpenID 隔离说明）
- [x] 文档包含错误处理与重连章节（WebSocket 关闭码 4004/4006/4007/4008/4009/4914/4915、指数退避重连策略、Session 持久化）
- [x] 文档包含语音处理章节（入站语音 SILK→WAV 转换、voice_wav_url 优先使用、出站语音必须转 SILK、支持格式列表）
- [x] 文档包含 Markdown 支持章节（Markdown 权限申请、msg_type=2、图片格式 ![#宽px #高px](url)）
- [x] 文档包含完整代码示例（基于 sliverp/qqbot 仓库的可运行 Python/TypeScript 示例）
- [x] 文档格式清晰，使用 Markdown 语法
- [x] 文档保存为 `/Users/yuhaichuan/Downloads/manus_qqbot_standalone/QQ_BOT_API_GUIDE.md`
