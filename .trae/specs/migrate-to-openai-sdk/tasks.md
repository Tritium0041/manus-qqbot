# Tasks

- [x] Task 1: 修改 ManusClient 初始化，使用 OpenAI SDK
  - [x] SubTask 1.1: 导入 `AsyncOpenAI` 从 `openai` 包
  - [x] SubTask 1.2: 修改 `__init__` 方法，使用 `AsyncOpenAI` 替代 `httpx.AsyncClient`
  - [x] SubTask 1.3: 配置正确的 `base_url` 和 `default_headers`

- [x] Task 2: 重构 `get_response` 方法使用 SDK
  - [x] SubTask 2.1: 使用 `self.client.responses.create()` 创建任务
  - [x] SubTask 2.2: 正确传递 `previous_response_id` 作为顶层参数
  - [x] SubTask 2.3: 使用 `self.client.responses.retrieve()` 轮询任务状态
  - [x] SubTask 2.4: 更新响应处理逻辑以适应 SDK 返回的对象类型

- [x] Task 3: 重构 `upload_file` 方法使用 SDK
  - [x] SubTask 3.1: 使用 `self.client.post()` 创建文件记录
  - [x] SubTask 3.2: 保留使用 `httpx` 下载外部文件和上传到预签名 URL 的逻辑
  - [x] SubTask 3.3: 更新错误处理以适应 SDK 异常类型

- [x] Task 4: 代码验证和测试
  - [x] SubTask 4.1: 运行代码检查确保无语法错误
  - [x] SubTask 4.2: 验证所有导入正确
  - [x] SubTask 4.3: 确保响应格式化逻辑正常工作

# Task Dependencies
- Task 1 必须先完成
- Task 2 和 Task 3 可以并行执行（都依赖于 Task 1）
- Task 4 依赖于 Task 1、Task 2、Task 3 全部完成
