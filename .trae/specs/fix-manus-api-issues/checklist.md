# Checklist

- [x] `previous_response_id` 作为 `responses.create()` 的顶层参数传递，而不是放在 `extra_body` 中
- [x] 只有在存在历史会话时才传递 `previous_response_id` 参数
- [x] 文件上传使用两步流程：先创建文件记录获取上传 URL，再 PUT 上传文件内容
- [x] 定义了 `FileCreate` 数据模型类，包含 `id`, `upload_url`, `status` 等字段
- [x] 使用 `client.post("/files", ...)` 创建文件记录
- [x] 使用 `httpx` 或 `requests` PUT 上传文件到预签名 URL
- [x] 处理文件上传过期（3分钟）和错误情况
- [x] 图片附件正确处理（根据场景选择 `input_image` 或 `input_file`）
- [x] 非图片附件使用 `input_file` 类型
- [x] 代码无语法错误，可以通过 Python 语法检查
- [x] 修复后的代码符合 Manus OpenAI SDK 兼容性文档要求
