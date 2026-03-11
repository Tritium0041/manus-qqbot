# Fix Manus API 调用问题 Spec

## Why
根据 `openai-compatibility.md` 文档检查代码库，发现 `manus_client.py` 中对 Manus API 的调用存在多处与官方文档不符的问题，可能导致多轮对话失效、文件上传失败等功能异常。

## What Changes
- 修复 `previous_response_id` 参数位置错误问题
- 修复文件上传流程，采用文档要求的两步上传机制
- 优化附件类型处理逻辑
- **BREAKING**: 修改 `upload_file` 方法签名和返回值处理

## Impact
- 受影响文件: `manus_qqbot/manus_client.py`
- 受影响功能: 多轮对话、文件上传、图片/文件消息发送
- 依赖: `openai>=1.100.2`

## ADDED Requirements

### Requirement: 正确的多轮对话参数传递
The system SHALL 按照 Manus 官方文档要求传递 `previous_response_id` 参数。

#### Scenario: 创建任务时传递 previous_response_id
- **WHEN** 用户有历史会话时调用 `get_response()`
- **THEN** `previous_response_id` 应该作为 `responses.create()` 的顶层参数传递
- **AND** 不应该放在 `extra_body` 中

**文档示例**:
```python
followup = client.responses.create(
    input=[{"role": "user", "content": [...]}],
    previous_response_id=response_id,  # 顶层参数
    extra_body={"task_mode": "agent", "agent_profile": "manus-1.6"},
)
```

### Requirement: 正确的文件上传流程
The system SHALL 按照 Manus 官方文档要求的两步流程上传文件。

#### Scenario: 上传文件到 Manus
- **WHEN** 调用 `upload_file()` 方法
- **THEN** 第一步: 创建文件记录获取上传 URL (`POST /files`)
- **AND** 第二步: 使用 PUT 请求上传文件内容到预签名 URL
- **AND** 返回文件 ID

**文档示例**:
```python
# Step 1: Create file record and get upload URL
file_record = client.post(
    "/files", 
    body={"filename": "document.pdf"}, 
    cast_to=FileCreate
)

# Step 2: Upload file content
upload_response = requests.put(file_record.upload_url, data=file_content)
```

**注意**: 预签名 URL 3 分钟后过期，文件 48 小时后自动删除。

### Requirement: 正确的附件类型处理
The system SHALL 根据附件类型选择正确的 input 类型。

#### Scenario: 处理图片附件
- **WHEN** 附件是图片类型
- **THEN** 使用 `type: "input_image"` 和 `file_id` 字段
- **OR** 根据使用场景选择 `input_file`

#### Scenario: 处理文件附件
- **WHEN** 附件是非图片类型
- **THEN** 使用 `type: "input_file"` 和 `file_id` 字段

## MODIFIED Requirements

### Requirement: ManusClient 类修复
**当前实现**:
```python
response = self.client.responses.create(
    input=[{"role": "user", "content": content}],
    extra_body={
        "task_mode": "agent",
        "agent_profile": "manus-1.6",
        "previous_response_id": previous_response_id,  # 错误位置
    },
)
```

**修改后**:
```python
kwargs = {
    "input": [{"role": "user", "content": content}],
    "extra_body": {
        "task_mode": "agent",
        "agent_profile": "manus-1.6",
    },
}
if previous_response_id:
    kwargs["previous_response_id"] = previous_response_id

response = self.client.responses.create(**kwargs)
```

### Requirement: upload_file 方法修复
**当前实现**: 直接使用 `self.client.files.create()` 上传

**修改后**: 实现两步上传流程
1. 调用 `POST /files` 创建文件记录
2. 使用 `httpx` PUT 上传文件内容
3. 返回文件 ID

## REMOVED Requirements
无移除需求。
