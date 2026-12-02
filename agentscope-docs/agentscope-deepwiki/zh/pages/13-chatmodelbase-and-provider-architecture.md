# ChatModelBase 与提供方架构

## 目的与范围

本页介绍支撑 AgentScope 2.0 中 LLM 集成的基础抽象类和实用工具。具体而言，它涵盖：
- `ChatModelBase` 抽象基类及其执行生命周期 [src/agentscope/model/_base.py:37-98]()。
- 方法模式（`_call_api`、`_parse_stream_response`、`_parse_completion_response`、`_format_tools`）。
- 标准化数据容器（`ChatResponse`、`ChatUsage` 和累积工具）[src/agentscope/model/_base.py:14-16]()、[src/agentscope/model/_utils.py:199-204]()。
- 通过 `CredentialBase` [src/agentscope/credential/_base.py:18-30]() 进行身份验证，以及 `OpenAICredential` [src/agentscope/credential/_openai.py:17-30]() 等具体凭据。
- 去中心化的模型卡 YAML 配置系统与发现机制 [src/agentscope/model/_base.py:135-180]()。

来源：[src/agentscope/model/_base.py:37-98]()、[src/agentscope/model/_base.py:135-180]()、[src/agentscope/model/_utils.py:199-204]()、[src/agentscope/credential/_base.py:18-30]()、[src/agentscope/credential/_openai.py:17-30]()

## 概览

模型集成层采用解耦架构，将模型执行逻辑、网络配置、API 身份验证和静态元数据分离：

1. **`ChatModelBase`**：定义核心执行模式（`__call__`、`_call_api`、`_call_api_with_structured_output`）的抽象基类 [src/agentscope/model/_base.py:37-38]()。
2. **`CredentialBase`**：管理 API 密钥、组织 ID 和提供方基础 URL 的基类 [src/agentscope/credential/_base.py:18-30]()、[src/agentscope/credential/_openai.py:17-30]()。
3. **`ModelCard`**：由 YAML 驱动的系统，用于定义模型能力、上下文窗口限制和默认参数 [src/agentscope/model/_base.py:135-180]()。
4. **提供方类**：将框架桥接到特定 REST 或 SDK 端点的具体实现（`OpenAIChatModel`、`DashScopeChatModel`）[src/agentscope/model/_openai_chat/_model.py:38-39]()。

### 类层次结构与空间映射

```mermaid
---
title: "ChatModel and Credential Class Hierarchy"
---
graph TD
    subgraph "NaturalLanguageSpace"
    A1["LLMCapabilitiesAndPrompts"]
    A2["APIAuthenticationAndSecrets"]
    end

    subgraph "CodeEntitySpace"
    B1["ChatModelBase"]
    B2["OpenAIChatModel"]
    B3["CredentialBase"]
    B4["OpenAICredential"]
    B5["ModelCard"]
    end

    A1 -->|ManagedBy| B5
    A2 -->|AuthenticatedBy| B3
    B1 -->|ExtendedBy| B2
    B3 -->|ExtendedBy| B4
    B3 -->|Instantiates| B1
    B5 -->|LoadedBy| B1
```
来源：[src/agentscope/model/_base.py:37-38]()、[src/agentscope/model/_openai_chat/_model.py:38-39]()、[src/agentscope/credential/_base.py:18-30]()、[src/agentscope/credential/_openai.py:17-30]()、[src/agentscope/model/_base.py:135-180]()

## ChatModelBase 接口与执行模式

`ChatModelBase` 类定义了所有提供方实现的契约。它管理重试、异常处理以及 API 调用的高层编排 [src/agentscope/model/_base.py:62-71]()、[src/agentscope/model/_base.py:184-198]()。

### 核心模式：`__call__` 与子类钩子

推理的入口点是 `__call__` 方法，它基于 `max_retries` 和 `retry_delay` 实现标准重试循环 [src/agentscope/model/_base.py:62-71]()、[src/agentscope/model/_base.py:184-198]()。它将实际的网络请求委托给提供方的 `_call_api` 实现。

子类实现一致的内部约定，将网络 I/O 与载荷转换解耦：
- `_format_tools(tools)`：将 AgentScope 的统一工具定义转换为提供方期望的 schema 格式。
- `_call_api(...)`：执行原始 HTTP 或基于 SDK 的客户端请求，返回完整响应或流式增量的异步生成器 [src/agentscope/model/_base.py:184-198]()。
- `_parse_stream_response(...)`：将原始流式分块转换为 AgentScope 标准化的增量结构。
- `_parse_completion_response(...)`：将非流式补全载荷转换为 `ChatResponse` 对象。

如果调用被取消（例如通过 `asyncio.CancelledError`），基类会拦截该取消并返回带有 `FinishedReason.INTERRUPTED` 的 `ChatResponse` [tests/model_base_test.py:171-187]()。对于流式调用，它使用 `_StreamAccumulator` 将增量收集为最终完整响应 [src/agentscope/model/_base.py:14-16]()、[src/agentscope/model/_utils.py:199-204]()。

| 方法 | 作用 | 返回类型 |
| :--- | :--- | :--- |
| `__call__` | 带重试逻辑的公共入口点 [src/agentscope/model/_base.py:184-198]() | `ChatResponse \| AsyncGenerator` |
| `_call_api` | 用于提供方特定 API 调用的抽象方法 [src/agentscope/model/_base.py:184-198]() | `ChatResponse \| AsyncGenerator` |
| `_get_retryable_exceptions` | 声明提供方特定的可重试错误类型 [src/agentscope/model/_base.py:101-110]() | `tuple[Type[Exception], ...]` |
| `_get_disable_thinking_kwargs` | 返回用于关闭推理/思考的提供方 kwargs [src/agentscope/model/_base.py:111-120]() | `dict` |
| `list_models` | 从本地 YAML 模型卡中发现模型 [src/agentscope/model/_base.py:135-180]() | `list[ModelCard]` |

来源：[src/agentscope/model/_base.py:62-198]()、[tests/model_base_test.py:171-187]()

## 模型响应、用量与累积

所有模型都返回标准化对象，以确保框架内的互操作性。

### ChatResponse、ChatUsage 与空间映射
`ChatResponse` 包含一系列内容块，体现现代 LLM 的多模态和智能体特性 [src/agentscope/model/_base.py:14-16]()。

```mermaid
---
title: "ChatResponse Content Blocks Mapping"
---
graph LR
    subgraph "NaturalLanguageSpace"
    N1["ModelGeneratedText"]
    N2["ChainOfThoughtReasoning"]
    N3["FunctionArguments"]
    N4["MultimodalAudioOrImage"]
    end

    subgraph "CodeEntitySpace"
    C1["TextBlock"]
    C2["ThinkingBlock"]
    C3["ToolCallBlock"]
    C4["DataBlock"]
    C5["ChatResponse"]
    C6["ChatUsage"]
    end

    N1 -->|MappedTo| C1
    N2 -->|MappedTo| C2
    N3 -->|MappedTo| C3
    N4 -->|MappedTo| C4
    C1 -->|ContainedIn| C5
    C2 -->|ContainedIn| C5
    C3 -->|ContainedIn| C5
    C4 -->|ContainedIn| C5
    C5 -->|HasUsage| C6
```
来源：[src/agentscope/model/_base.py:14-16]()、[src/agentscope/model/_utils.py:199-204]()

- **`ChatUsage`**：跟踪 token 数量和使用详情 [src/agentscope/model/_utils.py:9-9]()。
- **`FinishedReason`**：表示响应是成功完成（`COMPLETED`）、因长度停止，还是被中断（`INTERRUPTED`）[src/agentscope/model/_base.py:14-16]()。

### 流式累积
在流式传输期间，AgentScope 使用 `_StreamAccumulator` 高效合并增量。它通过将片段保留在列表中直到最终调用 `build()`，避免大型载荷带来的性能损失 [src/agentscope/model/_utils.py:199-204]()。

- **`_AccTextBlock`**：累积文本片段 [src/agentscope/model/_utils.py:22-41]()。
- **`_AccThinkingBlock`**：累积思维链片段并保留提供方特定的元数据 [src/agentscope/model/_utils.py:44-71]()。
- **`_AccToolCallBlock`**：累积 JSON 输入片段，并从起始增量中捕获工具 `name` [src/agentscope/model/_utils.py:74-100]()。
- **`_AccDataBlock`**：通过 `_AccBase64Source` 将 base64 增量解码为原始字节，然后在最后重新编码并完成 WAV 头部，从而处理音频流拼接 [src/agentscope/model/_utils.py:103-138]()、[src/agentscope/model/_utils.py:140-197]()。

来源：[src/agentscope/model/_base.py:14-16]()、[src/agentscope/model/_utils.py:22-197]()、[src/agentscope/model/_utils.py:199-204]()

## 凭据架构

凭据与模型逻辑解耦，从而实现安全处理和轻松轮换。每个 `ChatModelBase` 实例在初始化时都需要一个 `CredentialBase` 对象 [src/agentscope/model/_base.py:44-45]()。

`OpenAICredential` 等具体实现管理特定的 `api_key`（`SecretStr`）、组织字符串，以及提供方兼容网关所需的自定义基础 URL [src/agentscope/credential/_openai.py:17-30]()。基类定义了抽象方法，用于获取模型类并按提供方列出可用模型卡 [src/agentscope/credential/_base.py:18-145]()。

来源：[src/agentscope/model/_base.py:44-45]()、[src/agentscope/credential/_base.py:18-145]()、[src/agentscope/credential/_openai.py:17-30]()

## 模型卡 YAML 系统与发现

AgentScope 采用去中心化配置模式，模型定义以 YAML 文件形式存储在每个具体模型实现旁的提供方专用 `_models/` 目录中 [src/agentscope/model/_base.py:135-155]()。

`ModelCard` 类解析这些 YAML 声明，并通过 `ModelCard.from_yaml()` 将其与子类的内部 `Parameters` schema 关联 [src/agentscope/model/_base.py:165-170]()。`ChatModelBase.list_models()` 方法在运行时扫描该目录，动态呈现可用模型、上下文长度和参数默认值，而无需将模型目录硬编码到核心库中 [src/agentscope/model/_base.py:135-180]()。

来源：[src/agentscope/model/_base.py:135-180]()

## 提供方执行流程

下图展示模型请求的典型生命周期，从智能体发起调用到响应解析：

```mermaid
---
title: "Provider Execution Flow Sequence"
---
sequenceDiagram
    participant Agent as "Agent"
    participant Model as "ChatModelBase"
    participant API as "ProviderAPI"

    Agent->>Model: "__call__(messages, tools)"
    Model->>Model: "_format_tools(tools)"
    Model->>API: "_call_api()"
    API-->>Model: "StreamOrObjectResponse"
    Model->>Model: "_parse_stream_response() / _parse_completion_response()"
    Model-->>Agent: "ChatResponse | AsyncGenerator"
```
来源：[src/agentscope/model/_base.py:184-198]()

---
