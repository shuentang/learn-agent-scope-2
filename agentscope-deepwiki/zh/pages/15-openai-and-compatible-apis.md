# OpenAI 与兼容 API

本页介绍 AgentScope 中的 OpenAI 模型集成套件，涵盖标准的 `OpenAIChatModel`、用于 Responses API 的专用 `OpenAIResponseModel`（包括推理项和允许的工具）、通过 `XAIChatModel` 实现 xAI 原生 gRPC 集成、DeepSeek 和 Moonshot 的专用参数，以及 Volcengine 等提供方的 OpenAI 兼容集成模式。

---

## 概览

OpenAI 集成层提供构建在 `ChatModelBase` 之上的统一对话模型适配器。AgentScope 通过 `OpenAIResponseModel` 为 `o3` 和 `o4-mini` 等模型支持 **Responses API**，同时提供 xAI 的原生 gRPC 集成（`XAIChatModel`）、DeepSeek 和 Moonshot 的专用参数，以及 Volcengine 等提供方的灵活兼容选项。

| 组件 | 文件路径 | 用途 |
|-----------|-----------|---------|
| `OpenAIChatModel` | [src/agentscope/model/_openai_chat/_model.py:38-112]() | 标准 Chat Completions API 封装，支持音频/图像和 OpenAI 兼容端点。 |
| `OpenAIResponseModel` | [src/agentscope/model/_openai_response/_model.py:53-104]() | Responses API 封装，支持原生思考与 `reasoning_item_id`。 |
| `DeepSeekChatModel` | [src/agentscope/model/_deepseek/_model.py:26-76]() | DeepSeek 集成，支持思考模式（`reasoning_content`）和结构化输出回退。 |
| `XAIChatModel` | [src/agentscope/model/_xai/_model.py:30-91]() | 使用官方 gRPC 客户端（`xai_sdk`）的 xAI 集成。 |
| `MoonshotChatModel` | [src/agentscope/model/_moonshot/_model.py:26-76]() | Moonshot（Kimi K2/K3）集成，支持推理强度和 Kimi 专用参数。 |
| `VolcengineChatModel` | [src/agentscope/model/_volcengine/_model.py:27-78]() | 火山引擎方舟（Volcengine Ark）集成，支持方舟专用的推理强度和思考参数。 |

来源：[src/agentscope/model/_openai_chat/_model.py:38-112]()、[src/agentscope/model/_openai_response/_model.py:53-104]()、[src/agentscope/model/_deepseek/_model.py:26-76]()、[src/agentscope/model/_xai/_model.py:30-91]()、[src/agentscope/model/_moonshot/_model.py:26-76]()、[src/agentscope/model/_volcengine/_model.py:27-78]()

---

## 模型实现

### OpenAIChatModel（Chat Completions）

`OpenAIChatModel` 通过 `openai.AsyncClient` 实现标准的 OpenAI Chat Completions API [src/agentscope/model/_openai_chat/_model.py:170-177]()。它支持多模态输入（图像和音频）以及并行工具调用。

**关键参数：**
- `thinking_enable`：是否为推理模型（例如 `o3`、`o4-mini`）启用推理 [src/agentscope/model/_openai_chat/_model.py:51-60]()。
- `reasoning_effort`：控制推理深度（`none`、`minimal`、`low`、`medium`、`high`、`xhigh`）[src/agentscope/model/_openai_chat/_model.py:61-72]()。
- `parallel_tool_calls`：是否启用并行工具调用 [src/agentscope/model/_openai_chat/_model.py:90-94]()。
- `voice`：为 omni 风格模型指定音频输出语音，并隐式配置 `modalities` [src/agentscope/model/_openai_chat/_model.py:96-109]()。

来源：[src/agentscope/model/_openai_chat/_model.py:38-177]()

### OpenAIResponseModel（Responses API）

`OpenAIResponseModel` 使用 OpenAI 较新的 Responses API（`client.responses.create`）。该 API 为推理、文本输出和函数调用参数提供一流的流式事件，因此非常适合 `o3` 和 `o4-mini` 等推理模型。
`OpenAIResponseModel.Parameters` 类为该模型定义了特定参数，包括 `max_tokens`、`thinking_enable` 和 `reasoning_effort` [src/agentscope/model/_openai_response/_model.py:62-101]()。`_dump_reasoning_item` 函数序列化推理项以便历史重放，并排除 `null` 值以防止 API 拒绝 [src/agentscope/model/_openai_response/_model.py:32-50]()。该模型使用 `OpenAICredential` 进行身份验证，并使用 `OpenAIResponseFormatter` 进行消息格式化 [src/agentscope/model/_openai_response/_model.py:106-163]()。

标题："OpenAI Responses API Execution Flow"
```mermaid
graph TD
    RequestConstruction["OpenAIResponseModel._call_api()"] --> Formatter["OpenAIResponseFormatter.format()"]
    Formatter --> APIClient["openai.AsyncClient.responses.create()"]
    
    APIClient --> ResponseStream["ResponseStreamEvent / Response"]
    ResponseStream --> ContentAccumulation["ContentAccumulation"]
    ContentAccumulation --> ThinkingBlock["ThinkingBlock"]
    ContentAccumulation --> TextBlock["TextBlock"]
    ContentAccumulation --> ToolCallBlock["ToolCallBlock"]
```

来源：[src/agentscope/model/_openai_response/_model.py:32-163]()、[tests/model_openai_response_test.py:177-193]()

### DeepSeekChatModel

`DeepSeekChatModel` 使用 OpenAI 兼容客户端集成 DeepSeek 模型 [src/agentscope/model/_deepseek/_model.py:130-136]()。它原生支持思考模式，在该模式下，思维链推理会在最终答案之前通过 `reasoning_content` 字段返回。

**关键参数：**
- `thinking_enable`：启用推理链输出 [src/agentscope/model/_deepseek/_model.py:39-47]()。
- `reasoning_effort`：控制推理深度（`high`、`max`），并为标准推理强度级别提供兼容映射 [src/agentscope/model/_deepseek/_model.py:49-58]()。

来源：[src/agentscope/model/_deepseek/_model.py:26-136]()

### XAIChatModel（gRPC xai_sdk）

`XAIChatModel` 使用官方 gRPC `xai_sdk` 客户端而不是 REST 端点连接 xAI 模型 [src/agentscope/model/_xai/_model.py:30-37]()。这提供了对服务端智能体工具（如网页搜索和代码执行）以及高级推理控制的原生访问。

**实现细节：**
- 使用 `xai_sdk.AsyncClient` 进行 gRPC 传输 [src/agentscope/model/_xai/_model.py:160-168]()。
- 使用 `XAIChatFormatter` 将 `Msg` 对象映射为 `xai_sdk` proto 消息 [src/agentscope/model/_xai/_model.py:144-145]()。
- 为 `grok-3-mini` 等模型支持 `reasoning_effort`（`low`、`medium`、`high`）[src/agentscope/model/_xai/_model.py:60-70]()。

来源：[src/agentscope/model/_xai/_model.py:30-91]()、[src/agentscope/model/_xai/_model.py:160-185]()

### MoonshotChatModel（Kimi K2/K3）

`MoonshotChatModel` 通过 OpenAI 兼容接口提供与 Moonshot AI 模型（包括 Kimi K2 和 K3 系列）的集成 [src/agentscope/model/_moonshot/_model.py:130-135]()。

**关键特性：**
- `thinking_enable`：切换思考模式（对 `kimi-k2-thinking` 始终启用）[src/agentscope/model/_moonshot/_model.py:39-47]()。
- `reasoning_effort`：专门为 `kimi-k3` 支持 `low`、`high` 和 `max` 推理强度级别 [src/agentscope/model/_moonshot/_model.py:49-57]()。

来源：[src/agentscope/model/_moonshot/_model.py:26-135]()

### VolcengineChatModel（方舟引擎）

`VolcengineChatModel` 通过 OpenAI 兼容接口连接火山引擎方舟（Volcengine Ark）模型 [src/agentscope/model/_volcengine/_model.py:132-138]()。

**关键参数：**
- `thinking_enable`：启用或禁用思考模式；未设置时，方舟使用其默认自动模式 [src/agentscope/model/_volcengine/_model.py:40-47]()。
- `reasoning_effort`：控制推理深度（`minimal`、`low`、`medium`、`high`），其中 `minimal` 会禁用推理 [src/agentscope/model/_volcengine/_model.py:49-59]()。

来源：[src/agentscope/model/_volcengine/_model.py:27-138]()

---

## 请求路由与代码架构

本节将自然语言概念（如用户聊天请求和流式响应）直接对应到代码中的实现实体。

标题："NLP Request Dispatching to Model Implementations"
```mermaid
graph TD
    UserRequest["UserChatRequest"] --> AgentLoop["AgentReActLoop"]
    AgentLoop --> BaseModel["ChatModelBase._call_api()"]
    BaseModel --> OpenAIChat["OpenAIChatModel._call_api()"]
    BaseModel --> ResponseModel["OpenAIResponseModel._call_api()"]
    BaseModel --> DeepSeekModel["DeepSeekChatModel._call_api()"]
    BaseModel --> XAIModel["XAIChatModel._call_api()"]
    BaseModel --> MoonshotModel["MoonshotChatModel._call_api()"]
    BaseModel --> VolcengineModel["VolcengineChatModel._call_api()"]
    OpenAIChat --> AsyncClientOpenAI["openai.AsyncClient.chat.completions.create"]
    ResponseModel --> AsyncClientResponse["openai.AsyncClient.responses.create"]
    DeepSeekModel --> AsyncClientDS["openai.AsyncClient.chat.completions.create"]
    MoonshotModel --> AsyncClientMoon["openai.AsyncClient.chat.completions.create"]
    VolcengineModel --> AsyncClientVolc["openai.AsyncClient.chat.completions.create"]
    XAIModel --> XAISdkClient["xai_sdk.AsyncClient"]
```

来源：[src/agentscope/model/_openai_chat/_model.py:38]()、[src/agentscope/model/_openai_response/_model.py:53]()、[src/agentscope/model/_deepseek/_model.py:26]()、[src/agentscope/model/_moonshot/_model.py:26]()、[src/agentscope/model/_volcengine/_model.py:27]()、[src/agentscope/model/_xai/_model.py:30]()

标题："Streaming Response Parsing and Block Accumulation"
```mermaid
graph TD
    StreamChunk["StreamingAPIChunk"] --> ModelParser["OpenAIResponseModel._call_api() / OpenAIChatModel"]
    ModelParser --> FormatterInvoke["OpenAIResponseFormatter.format()"]
    ModelParser --> ResponseBuilder["ChatResponse / ChatUsage"]
    ResponseBuilder --> ThinkingBlock["ThinkingBlock"]
    ResponseBuilder --> TextBlock["TextBlock"]
    ResponseBuilder --> ToolCallBlock["ToolCallBlock"]
```

来源：[src/agentscope/model/_openai_chat/_model.py:38]()、[src/agentscope/model/_openai_response/_model.py:53]()、[src/agentscope/formatter/_openai_response_formatter.py:162]()

---

## 技术架构

标题："OpenAI and Compatible Provider Class Hierarchy"
```mermaid
classDiagram
    class ChatModelBase {
        <<abstract>>
        +_call_api()
    }
    class OpenAIChatModel {
        +Parameters parameters
        +OpenAIChatFormatter formatter
        +_call_api()
    }
    class OpenAIResponseModel {
        +Parameters parameters
        +OpenAIResponseFormatter formatter
        +_call_api()
    }
    class DeepSeekChatModel {
        +Parameters parameters
        +DeepSeekChatFormatter formatter
        +_call_api()
    }
    class XAIChatModel {
        +Parameters parameters
        +XAIChatFormatter formatter
        +_call_api()
    }
    class MoonshotChatModel {
        +Parameters parameters
        +MoonshotChatFormatter formatter
        +_call_api()
    }
    class VolcengineChatModel {
        +Parameters parameters
        +VolcengineChatFormatter formatter
        +_call_api()
    }

    ChatModelBase <|-- OpenAIChatModel
    ChatModelBase <|-- OpenAIResponseModel
    ChatModelBase <|-- DeepSeekChatModel
    ChatModelBase <|-- XAIChatModel
    ChatModelBase <|-- MoonshotChatModel
    ChatModelBase <|-- VolcengineChatModel
```

来源：[src/agentscope/model/_openai_chat/_model.py:38]()、[src/agentscope/model/_openai_response/_model.py:53]()、[src/agentscope/model/_deepseek/_model.py:26]()、[src/agentscope/model/_xai/_model.py:30]()、[src/agentscope/model/_moonshot/_model.py:26]()、[src/agentscope/model/_volcengine/_model.py:27]()

---
