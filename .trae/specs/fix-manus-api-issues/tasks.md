# Tasks

- [x] Task 1: 修复 `previous_response_id` 参数位置错误
  - [x] SubTask 1.1: 修改 `get_response()` 方法，将 `previous_response_id` 移到 `responses.create()` 的顶层参数
  - [x] SubTask 1.2: 确保只有在有历史会话时才传递 `previous_response_id`
  - [x] SubTask 1.3: 测试多轮对话功能是否正常工作

- [x] Task 2: 修复文件上传流程
  - [x] SubTask 2.1: 定义 `FileCreate` 数据模型类
  - [x] SubTask 2.2: 实现第一步：调用 `POST /files` 创建文件记录获取上传 URL
  - [x] SubTask 2.3: 实现第二步：使用 PUT 请求上传文件内容到预签名 URL
  - [x] SubTask 2.4: 处理上传过期和错误情况
  - [x] SubTask 2.5: 测试文件上传功能

- [x] Task 3: 优化附件类型处理
  - [x] SubTask 3.1: 检查图片附件使用 `input_image` 还是 `input_file` 类型
  - [x] SubTask 3.2: 确保非图片附件使用 `input_file` 类型
  - [x] SubTask 3.3: 测试不同类型附件的处理

- [x] Task 4: 代码验证和测试
  - [x] SubTask 4.1: 运行代码检查确保无语法错误
  - [x] SubTask 4.2: 验证修复后的代码符合 Manus 文档要求

# Task Dependencies
- Task 1 和 Task 2 可以并行执行
- Task 3 依赖于 Task 2（需要文件上传功能正常）
- Task 4 依赖于 Task 1、Task 2、Task 3 全部完成
