# 消息协议与内容块

本页详细说明 AgentScope 2.0 中的消息协议与内容块系统。内容涵盖 `Msg` 的结构定义、所有可用的 `ContentBlock` 类型、来源（source）类型、基于角色的约束，以及通过 `append_event` 实现的事件驱动累积。

## 概述

AgentScope 采用基于块的架构，其中每条消息都是一组结构化 `ContentBlock` 对象的集合。该设计实现了：

- **类型安全的通信**：每个块都使用 Pydantic 定义了严格的 schema [src/agentscope/message/_block.py:11-184]()。
- **流式粒度**：消息可以通过针对特定块的事件进行增量更新 [src/agentscope/message/_base.py:211-224]()。
- **智能体推理**：在消息生命周期中显式支持 "Thinking" 与 "Tool Call" 状态 [src/agentscope/message/_block.py:26-53]()、[src/agentscope/message/_block.py:138-183]()。
- **基于角色的校验**：消息根据发送者的角色（`user`、`assistant` 或 `system`）强制执行约束 [src/agentscope/message/_base.py:120-130]()。

来源：[src/agentscope/message/_block.py:11-184]()、[src/agentscope/message/_base.py:120-224]()

## Msg 结构

`Msg` 类是信息交换的基本单元，继承自 Pydantic 的 `BaseModel` [src/agentscope/message/_base.py:70]()。

### 消息角色与约束
AgentScope 通过 `validate_role_content` 依据消息角色对内容块实施严格校验 [src/agentscope/message/_base.py:120-130]()：

| 角色 | 允许的块类型 | 逻辑 / 引用 |
| :--- | :--- | :--- |
| `user` | `TextBlock`、`DataBlock` | `_assert_user_content_blocks` [src/agentscope/message/_base.py:32-40]() |
| `system` | `TextBlock` | `_assert_system_content_blocks` [src/agentscope/message/_base.py:41-48]() |
| `assistant` | 所有类型（`text`、`thinking`、`tool_call`、`tool_result`、`data`、`hint`） | 无严格限制 [src/agentscope/message/_base.py:127-128]() |

来源：[src/agentscope/message/_base.py:32-130]()

### 核心属性
| 属性 | 类型 | 描述 |
| :--- | :--- | :--- |
| `name` | `str` | 发送者的名称 [src/agentscope/message/_base.py:78]()。 |
| `content` | `list[ContentBlock]` | 一组结构化块 [src/agentscope/message/_base.py:80]()。 |
| `role` | `Literal` | 取值为 `user`、`assistant` 或 `system` 之一 [src/agentscope/message/_base.py:82]()。 |
| `id` | `str` | 唯一的消息标识符，由 `_generate_id` 生成 [src/agentscope/message/_base.py:84]()。 |
| `usage` | `Usage \| None` | Token 消耗详情（输入/输出）[src/agentscope/message/_base.py:96]()。 |
| `metadata` | `dict` | 用于扩展的任意键值对 [src/agentscope/message/_base.py:92]()。 |
| `created_at` | `str` | 消息创建时间的 ISO 时间戳 [src/agentscope/message/_base.py:94]()。 |
| `finished_at` | `str \| None` | 消息的完成时间 [src/agentscope/message/_base.py:104]()。 |
| `finished_reason` | `ReplyFinishedReason \| None` | 回复的终止原因（例如 `COMPLETED`、`INTERRUPTED`、`EXCEED_MAX_ITERS`）[src/agentscope/message/_base.py:106-108]()。 |
| `structured_output` | `dict \| None` | 在请求且成功生成时的结构化输出 [src/agentscope/message/_base.py:109-114]()。 |
| `error` | `ErrorInfo \| None` | 当 `finished_reason` 为 `ERROR` 时的结构化错误信息 [src/agentscope/message/_base.py:115-117]()。 |

来源：[src/agentscope/message/_base.py:70-117]()

## 内容块类型

内容块类型定义了任意消息的构建单元 [src/agentscope/message/_block.py:11-184]()。

### 文本与推理块
- **TextBlock**：表示标准文本内容 [src/agentscope/message/_block.py:11-24]()。
- **ThinkingBlock**：捕获内部推理或 "思维链"。它通过 `ConfigDict(extra="allow")` 允许提供方特有的额外字段 [src/agentscope/message/_block.py:26-53]()。
- **HintBlock**：用于在推理-行动循环中向 LLM 提供指令或提示。当传递给 LLM API 时，hint 块会被转换为一条 user 消息 [src/agentscope/message/_block.py:101-126]()。

来源：[src/agentscope/message/_block.py:11-126]()

### 多模态数据块
`DataBlock` 处理图像、音频和视频等二进制内容 [src/agentscope/message/_block.py:83-99]()。它使用 `source` 字段：
- **URLSource**：一个合法的 URI 字符串及其 MIME `media_type` [src/agentscope/message/_block.py:67-81]()。
- **Base64Source**：内联的 base64 编码数据字符串及其 MIME `media_type` [src/agentscope/message/_block.py:56-65]()。

来源：[src/agentscope/message/_block.py:56-99]()

### 工具交互块
工具交互跟踪执行状态：
- **ToolCallBlock**：跟踪工具调用，字段包括 `id`、`name`、`input` 和 `state`（`ToolCallState`）[src/agentscope/message/_block.py:138-151]()。`state` 字段会依次经历 `PENDING`、`ASKING`、`ALLOWED`、`SUBMITTED` 和 `FINISHED` [src/agentscope/message/_block.py:151-175]()。
- **ToolResultBlock**：表示工具执行的结果，包含其 `output` 与 `state`（`ToolResultState`）[src/agentscope/message/_block.py:186-235]()。

来源：[src/agentscope/message/_block.py:138-235]()

## 数据流：从代码到协议

### 图：自然语言空间到消息与块实体

```mermaid
graph TB
    subgraph NaturalLanguageSpace
        UserPrompt["User Prompt Text"]
        ModelReasoning["Model Reasoning Text"]
        ToolCallRequest["Tool Call Request"]
        ToolResultOutput["Tool Result Output"]
    end

    subgraph CodeEntitySpace
        UserMsg["UserMsg (src/agentscope/message/_base.py)"]
        AssistantMsg["AssistantMsg (src/agentscope/message/_base.py)"]
        TextBlock["TextBlock (src/agentscope/message/_block.py)"]
        ThinkingBlock["ThinkingBlock (src/agentscope/message/_block.py)"]
        ToolCallBlock["ToolCallBlock (src/agentscope/message/_block.py)"]
        ToolResultBlock["ToolResultBlock (src/agentscope/message/_block.py)"]
        
        UserPrompt -->|"Becomes"| UserMsg
        UserMsg -->|"Contains"| TextBlock
        
        ModelReasoning -->|"Becomes"| ThinkingBlock
        ToolCallRequest -->|"Becomes"| ToolCallBlock
        ToolResultOutput -->|"Becomes"| ToolResultBlock

        AssistantMsg -->|"Can contain"| TextBlock
        AssistantMsg -->|"Can contain"| ThinkingBlock
        AssistantMsg -->|"Can contain"| ToolCallBlock
        AssistantMsg -->|"Can contain"| ToolResultBlock
    end
```
来源：[src/agentscope/message/_base.py:70-130]()、[src/agentscope/message/_block.py:11-235]()

### 图：多模态来源到 DataBlock 的映射

```mermaid
graph TB
    subgraph NaturalLanguageSpace
        LocalImage["Local Image File"]
        RemoteImage["Remote Image URL"]
        AudioClip["Audio Clip Data"]
    end

    subgraph CodeEntitySpace
        Base64Source["Base64Source (src/agentscope/message/_block.py)"]
        URLSource["URLSource (src/agentscope/message/_block.py)"]
        DataBlock["DataBlock (src/agentscope/message/_block.py)"]
        
        LocalImage -->|"Encoded as"| Base64Source
        RemoteImage -->|"Referenced by"| URLSource
        AudioClip -->|"Encoded as"| Base64Source
        
        Base64Source -->|"Used in"| DataBlock
        URLSource -->|"Used in"| DataBlock
    end
```
来源：[src/agentscope/message/_block.py:56-99]()

## 流式与事件累积

`Msg` 对象是响应式的。在流式执行期间，智能体会发出 `AgentEvent` 对象。`Msg.append_event(event)` 方法会实时变更消息状态 [src/agentscope/message/_base.py:211-224]()。该方法对于从细粒度事件流构建完整的 `Msg` 对象至关重要，如 `tests/event_to_message_test.py` 中所示 [tests/event_to_message_test.py:186-219]()。

来源：[src/agentscope/message/_base.py:211-224]()、[tests/event_to_message_test.py:186-219]()

### 图：经由事件流的消息生命周期

```mermaid
sequenceDiagram
    participant Agent as "Agent (src/agentscope/agent)"
    participant Msg as "Msg (src/agentscope/message/_base.py)"
    participant EventStream as "AgentEvent Stream (src/agentscope/event/_event.py)"
    
    Agent->>EventStream: "Emit ReplyStartEvent"
    EventStream->>Msg: "append_event(ReplyStartEvent)"
    Note over Msg: "Initializes Msg with reply_id, name, role"
    
    Agent->>EventStream: "Emit TextBlockStartEvent"
    EventStream->>Msg: "append_event(TextBlockStartEvent)"
    Note over Msg: "Adds new TextBlock to content"
    
    Agent->>EventStream: "Emit TextBlockDeltaEvent"
    EventStream->>Msg: "append_event(TextBlockDeltaEvent, delta='Hello')"
    Note over Msg: "Appends 'Hello' to TextBlock.text"
    
    Agent->>EventStream: "Emit ThinkingBlockStartEvent"
    EventStream->>Msg: "append_event(ThinkingBlockStartEvent)"
    Note over Msg: "Adds new ThinkingBlock to content"
    
    Agent->>EventStream: "Emit ThinkingBlockDeltaEvent"
    EventStream->>Msg: "append_event(ThinkingBlockDeltaEvent, delta='thinking...')"
    Note over Msg: "Appends 'thinking...' to ThinkingBlock.thinking"
    
    Agent->>EventStream: "Emit ToolCallStartEvent"
    EventStream->>Msg: "append_event(ToolCallStartEvent)"
    Note over Msg: "Adds new ToolCallBlock (state='pending')"
    
    Agent->>EventStream: "Emit ToolCallDeltaEvent"
    EventStream->>Msg: "append_event(ToolCallDeltaEvent, delta='{\"tool\":\"foo\"}')"
    Note over Msg: "Accumulates ToolCallBlock.input"
    
    Agent->>EventStream: "Emit RequireUserConfirmEvent"
    EventStream->>Msg: "append_event(RequireUserConfirmEvent)"
    Note over Msg: "Updates ToolCallBlock.state to 'asking'"
    
    Agent->>EventStream: "Emit UserConfirmResultEvent (approved)"
    EventStream->>Msg: "append_event(UserConfirmResultEvent)"
    Note over Msg: "Updates ToolCallBlock.state to 'allowed'"
    
    Agent->>EventStream: "Emit ToolResultStartEvent"
    EventStream->>Msg: "append_event(ToolResultStartEvent)"
    Note over Msg: "Adds new ToolResultBlock"
    
    Agent->>EventStream: "Emit ToolResultTextDeltaEvent"
    EventStream->>Msg: "append_event(ToolResultTextDeltaEvent, delta='Result text')"
    Note over Msg: "Appends to ToolResultBlock.output"
    
    Agent->>EventStream: "Emit ReplyEndEvent"
    EventStream->>Msg: "append_event(ReplyEndEvent)"
    Note over Msg: "Sets Msg.finished_at and Msg.finished_reason"
```
来源：[src/agentscope/message/_base.py:211-224]()、[src/agentscope/event/_event.py:25-68]()、[tests/event_to_message_test.py:186-219]()

### 关键的事件到块映射
- **TextBlockStartEvent**、**TextBlockDeltaEvent**、**TextBlockEndEvent**：管理 `TextBlock` 的生命周期与内容累积 [src/agentscope/event/_event.py:160-196]()。
- **ThinkingBlockStartEvent**、**ThinkingBlockDeltaEvent**、**ThinkingBlockEndEvent**：管理 `ThinkingBlock` 的生命周期与内容累积 [src/agentscope/event/_event.py:42-45]()。
- **DataBlockStartEvent**、**DataBlockDeltaEvent**、**DataBlockEndEvent**：管理 `DataBlock` 的生命周期与内容累积 [src/agentscope/event/_event.py:197-214]()。
- **ToolCallStartEvent**、**ToolCallDeltaEvent**、**ToolCallEndEvent**：管理 `ToolCallBlock` 的生命周期与输入累积 [src/agentscope/event/_event.py:48-51]()。
- **ToolResultStartEvent**、**ToolResultTextDeltaEvent**、**ToolResultDataDeltaEvent**、**ToolResultEndEvent**：管理 `ToolResultBlock` 的生命周期与输出累积（文本或数据）[src/agentscope/event/_event.py:52-56]()。
- **RequireUserConfirmEvent**：将 `ToolCallBlock` 的状态变为 `ASKING` [src/agentscope/event/_event.py:59]()。
- **UserConfirmResultEvent**：根据用户确认结果更新 `ToolCallBlock` 状态（例如 `ALLOWED` 或 `FINISHED`）[src/agentscope/event/_event.py:62]()。
- **RequireExternalExecutionEvent**：将 `ToolCallBlock` 的状态变为 `SUBMITTED` [src/agentscope/event/_event.py:60]()。
- **ExternalExecutionResultEvent**：直接向消息内容追加一个 `ToolResultBlock` [src/agentscope/event/_event.py:64]()。
- **ModelCallEndEvent**：更新 `Msg` 对象的 `usage` 字段 [src/agentscope/event/_event.py:138-157]()。
- **ReplyEndEvent**：为 `Msg` 设置 `finished_at` 时间戳与 `finished_reason` [src/agentscope/event/_event.py:111-125]()。

来源：[src/agentscope/event/_event.py:25-68]()、[src/agentscope/event/_event.py:111-214]()、[tests/event_to_message_test.py:30-63]()

## 辅助方法

`Msg` 类提供了用于访问和过滤内容的工具方法：
- `get_text_content(separator)`：将所有 `TextBlock` 内容拼接为单个字符串 [src/agentscope/message/_base.py:155-159]()。
- `get_content_blocks(block_type)`：返回与指定类型匹配的、经过过滤的块序列 [src/agentscope/message/_base.py:160-197]()。
- `has_content_blocks(block_type)`：检查消息是否包含给定类型的块 [src/agentscope/message/_base.py:131-154]()。

来源：[src/agentscope/message/_base.py:131-197]()

---
