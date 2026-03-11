# Migrate Manus Client to OpenAI SDK Spec

## Why
根据 `openai-compatibility.md` 文档，Manus API 完全兼容 OpenAI Python SDK。当前代码使用直接的 HTTP 调用 (httpx)，改为使用 OpenAI SDK 可以：
1. 代码更加简洁和符合官方推荐做法
2. 利用 SDK 提供的类型提示和自动补全
3. 更好的错误处理和响应解析
4. 更容易维护和升级

## What Changes
- 将 `ManusClient` 从使用 `httpx.AsyncClient` 改为使用 `openai.AsyncOpenAI` SDK
- 使用 `client.responses.create()` 和 `client.responses.retrieve()` 替代直接 HTTP 调用
- 使用 `client.post()` 和 `client.files.retrieve()` 处理文件相关操作
- 保持现有的 `SessionManager` 集成和会话管理逻辑
- 保持现有的响应格式化逻辑

## Impact
- 受影响文件: `manus_qqbot/manus_client.py`
- 受影响功能: 所有 Manus API 调用（创建任务、轮询结果、文件上传）
- 新增依赖: `openai>=1.100.2`
- 移除依赖: 无（httpx 仍用于下载外部文件）

## ADDED Requirements

### Requirement: 使用 OpenAI SDK 初始化客户端
The system SHALL 使用 `openai.AsyncOpenAI` 初始化 Manus 客户端。

#### Scenario: 初始化 ManusClient
- **WHEN** 创建 `ManusClient` 实例
- **THEN** 使用 `AsyncOpenAI` 作为底层客户端
- **AND** 设置 `base_url="https://api.manus.im"`
- **AND** 通过 `default_headers={"API_KEY": api_key}` 传递认证信息

**文档示例**:
```python
from openai import AsyncOpenAI

self.client = AsyncOpenAI(
    base_url="https://api.manus.im",
    api_key="**",  # 占位符
    default_headers={"API_KEY": self.api_key},
)
```

### Requirement: 使用 SDK 创建和轮询任务
The system SHALL 使用 `client.responses.create()` 和 `client.responses.retrieve()` 方法。

#### Scenario: 创建任务
- **WHEN** 调用 `get_response()` 方法
- **THEN** 使用 `self.client.responses.create()` 创建任务
- **AND** 使用 `self.client.responses.retrieve()` 轮询任务状态
- **AND** `previous_response_id` 作为顶层参数传递

**文档示例**:
```python
# 创建任务
response = await self.client.responses.create(
    input=[{"role": "user", "content": content}],
    extra_body={
        "task_mode": "agent",
        "agent_profile": "manus-1.6",
    },
)

# 轮询任务
while response.status in ["running", "pending"]:
    await asyncio.sleep(3)
    response = await self.client.responses.retrieve(response_id=task_id)
```

### Requirement: 使用 SDK 处理文件操作
The system SHALL 使用 SDK 方法处理文件相关操作。

#### Scenario: 创建文件记录获取上传 URL
- **WHEN** 调用 `upload_file()` 方法
- **THEN** 使用 `self.client.post("/files", ...)` 创建文件记录
- **AND** 使用 `self.client.files.retrieve()` 检查文件状态

**文档示例**:
```python
file_record = await self.client.post(
    "/files",
    body={"filename": filename},
    cast_to=FileCreate,
)
```

## MODIFIED Requirements

### Requirement: ManusClient 类重构
**当前实现**:
```python
class ManusClient:
    def __init__(self, api_key: str, session_manager: SessionManager):
        self.api_key = api_key
        self.session_manager = session_manager
        self.base_url = "https://api.manus.im/v1"
        self.http_client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"API_KEY": api_key},
            timeout=120.0,
        )
```

**修改后**:
```python
from openai import AsyncOpenAI

class ManusClient:
    def __init__(self, api_key: str, session_manager: SessionManager):
        self.api_key = api_key
        self.session_manager = session_manager
        self.client = AsyncOpenAI(
            base_url="https://api.manus.im",
            api_key="**",  # 占位符
            default_headers={"API_KEY": api_key},
        )
```

### Requirement: get_response 方法重构
**当前实现**:
```python
response = await self.http_client.post("/responses", json=data)
response.raise_for_status()
result = response.json()
# 轮询...
poll_response = await self.http_client.get(f"/responses/{task_id}")
```

**修改后**:
```python
response = await self.client.responses.create(**kwargs)
# 轮询...
response = await self.client.responses.retrieve(response_id=task_id)
```

### Requirement: upload_file 方法重构
**当前实现**:
```python
create_response = await self.http_client.post("/files", json={"filename": filename})
create_response.raise_for_status()
file_record = FileCreate(**create_response.json())
```

**修改后**:
```python
file_record = await self.client.post(
    "/files",
    body={"filename": filename},
    cast_to=FileCreate,
)
```

## REMOVED Requirements
无移除需求。
