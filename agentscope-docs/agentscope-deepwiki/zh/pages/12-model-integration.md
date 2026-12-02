# 模型集成

## 目的与范围

本文介绍 AgentScope 的模型集成层，它提供了与多个大语言模型（LLM）提供方、嵌入模型、文本转语音服务、分类器、语音识别（ASR）以及动态路由机制交互的统一接口。该集成层抽象掉各提供方特有的 API 差异，同时暴露工具调用、流式传输、结构化输出和多模态内容等通用能力。

关于智能体如何使用这些模型，请参阅[智能体系统](#2)。关于消息格式化和内容块的详细信息，请参阅[消息协议与内容块](#2.4)。关于模型与工具的集成，请参阅[工具系统](#4)。

来源：[src/agentscope/model/_base.py:37-38]()、[src/agentscope/credential/_factory.py:19-48]()

## 架构概览

AgentScope 实现了提供方抽象模式，所有 LLM 集成都继承自 `ChatModelBase` [src/agentscope/model/_base.py:37-38]() 并实现统一接口。每个提供方自行处理 API 通信、响应解析和功能映射，同时通过 `CredentialBase` [src/agentscope/model/_base.py:44-45]() 和格式化器 [src/agentscope/formatter/__init__.py:1-68]() 向智能体呈现一致的接口。

### 核心模型层次结构

下图将模型提供方的自然语言概念与其在 `agentscope.model` 中对应的代码实体联系起来。

标题："Model Integration Class Hierarchy"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        NLP["DashScopeProvider" / "OpenAIProvider" / "GeminiProvider"]
    end

    subgraph "CodeEntitySpace"
        A["ChatModelBase"] --> B["src/agentscope/model/_base.py"]
        C["CredentialBase"] --> D["src/agentscope/credential/_base.py"]
        E["CredentialFactory"] --> F["src/agentscope/credential/_factory.py"]
        
        G["DashScopeChatModel"] --> H["src/agentscope/model/_dashscope.py"]
        I["OpenAIChatModel"] --> J["src/agentscope/model/_openai_chat.py"]
        K["GeminiChatModel"] --> L["src/agentscope/model/_gemini.py"]
        M["AnthropicChatModel"] --> N["src/agentscope/model/_anthropic.py"]
        O["OllamaChatModel"] --> P["src/agentscope/model/_ollama.py"]
        Q["DeepSeekChatModel"] --> R["src/agentscope/model/_deepseek.py"]
        S["XAIChatModel"] --> T["src/agentscope/model/_xai.py"]
        U["MoonshotChatModel"] --> V["src/agentscope/model/_moonshot.py"]
        W["VolcengineChatModel"] --> X["src/agentscope/model/_volcengine.py"]
        MM["MiniMaxChatModel"] --> MN["src/agentscope/model/_minimax.py"]
    end
    
    NLP -.-> G
    NLP -.-> I
    NLP -.-> K
    
    A --> G
    A --> I
    A --> K
    A --> M
    A --> O
    A --> Q
    A --> S
    A --> U
    A --> W
    A --> MM
```

来源：[src/agentscope/model/_base.py:37-38]()、[src/agentscope/credential/_factory.py:19-48]()、[src/agentscope/model/__init__.py:8-18]()

### ChatModelBase 与提供方架构

`ChatModelBase` 接口 [src/agentscope/model/_base.py:37-38]() 定义了所有对话模型的契约。关键模式包括用于执行请求的 `__call__` / `_call_api` [src/agentscope/model/_base.py:182-199]()、响应解析，以及用于将 AgentScope 工具模式映射为各提供方特定载荷的工具格式化。它还通过 `_get_retryable_exceptions` [src/agentscope/model/_base.py:101-109]() 管理重试逻辑，并支持通过模型卡 YAML 系统列出模型 [src/agentscope/model/_base.py:135-180]()。

详细信息请参阅 [ChatModelBase 与提供方架构](#3.1)。

来源：[src/agentscope/model/_base.py:37-180]()

## 提供方实现

### DashScope 集成

`DashScopeChatModel` 类提供与阿里巴巴 DashScope API 的集成，支持多模态、思考参数（`thinking_enable`、`thinking_budget`）以及使用 OpenAI 兼容客户端等高级功能 [src/agentscope/model/_dashscope.py:34-112]()。

详细信息请参阅 [DashScope 集成](#3.2)。

来源：[src/agentscope/model/_dashscope.py:34-112]()

### OpenAI 与兼容 API

该集成涵盖标准 OpenAI 模型以及 DeepSeek、XAI、Moonshot、火山引擎方舟（Volcengine Ark）和 MiniMax 等兼容提供方 [src/agentscope/model/__init__.py:13-18]()。

- **OpenAIChatModel 与 OpenAIResponseModel**：支持标准对话补全以及推理模型（o1、o3）[src/agentscope/model/_openai_chat.py:35-35]()、[src/agentscope/model/_openai_response.py:25-35]()。
- **DeepSeekChatModel**：专门针对 DeepSeek 的推理轨迹（`reasoning_content`）[src/agentscope/model/_deepseek.py:26-77]()。
- **MoonshotChatModel 与 VolcengineChatModel**：集成 Moonshot AI（Kimi）和火山引擎方舟（Doubao）模型，支持思考模式 [src/agentscope/model/_moonshot.py:26-75]()、[src/agentscope/model/_volcengine.py:25-80]()。
- **MiniMaxChatModel**：通过 MiniMax 的 Anthropic 兼容 API 集成 MiniMax M 系列模型，支持思考参数和多模态输入 [src/agentscope/model/_minimax.py:26-75]()、[src/agentscope/credential/_minimax.py:17-42]()、[scripts/model_examples/minimax_call.py:34-45]()、[scripts/model_examples/minimax_multiagent_multimodal.py:29-38]()。

详细信息请参阅 [OpenAI 与兼容 API](#3.3)。

来源：[src/agentscope/model/_openai_chat.py:35-108]()、[src/agentscope/model/_deepseek.py:26-77]()、[src/agentscope/model/_moonshot.py:26-75]()、[src/agentscope/model/_minimax.py:26-75]()、[src/agentscope/credential/_minimax.py:17-42]()、[scripts/model_examples/minimax_call.py:34-45]()、[scripts/model_examples/minimax_multiagent_multimodal.py:29-38]()

### Gemini、Anthropic 与 Ollama

- **GeminiChatModel**：处理 Gemini API 复杂的 JSON schema 清理和思考部分 [src/agentscope/model/_gemini.py:33-140]()。
- **AnthropicChatModel**：管理基于事件的流式传输和扩展思考模式 [src/agentscope/model/_anthropic.py:27-96]()。
- **OllamaChatModel**：提供本地模型集成，支持 `deepseek-r1` 等思考模型 [src/agentscope/model/_ollama.py:25-53]()。

详细信息请参阅 [Gemini 与 Anthropic 集成](#3.4)。

来源：[src/agentscope/model/_gemini.py:33-140]()、[src/agentscope/model/_anthropic.py:27-96]()、[src/agentscope/model/_ollama.py:25-53]()

## 消息格式化器

`FormatterBase` 架构负责将 AgentScope 的消息历史转换为各提供方所需的特定载荷格式 [src/agentscope/formatter/_formatter_base.py:1-25]()。

| 格式化器类 | 用途 | 源文件 |
|-----------------|---------|-------------|
| `ChatFormatter` | 标准的单智能体对话格式化。 | `src/agentscope/formatter/_formatter_base.py` |
| `MultiAgentFormatter` | 使用共享转录处理多智能体历史展平。 | `src/agentscope/formatter/_formatter_base.py` |
| `TruncatedFormatterBase` | 支持上下文窗口截断的格式化器基类。 | `src/agentscope/formatter/_formatter_base.py` |

`agentscope.formatter` 包包含特定于提供方的实现，例如 `DashScopeChatFormatter`、`OpenAIChatFormatter`、`AnthropicChatFormatter`、`GeminiChatFormatter`、`OllamaChatFormatter`、`DeepSeekChatFormatter`、`OpenAIResponseFormatter`、`MiniMaxChatFormatter`、`MoonshotChatFormatter`、`XAIChatFormatter` 和 `VolcengineChatFormatter`，每个实现都有对应的 `MultiAgentFormatter` 变体 [src/agentscope/formatter/__init__.py:5-48]()。

详细信息请参阅[消息格式化器](#3.5)。

来源：[src/agentscope/formatter/__init__.py:1-68]()

## 响应与消息结构

### ChatResponse 与内容块

所有模型提供方都以统一的 `ChatResponse` 格式返回响应 [src/agentscope/model/_model_response.py:14-14]()。在流式传输期间，`_StreamAccumulator` [src/agentscope/model/_utils.py:199-204]() 将增量收集到结构化内容块中，例如 `TextBlock`、`ThinkingBlock`、`ToolCallBlock` 和 `DataBlock` [src/agentscope/model/_base.py:23-30]()。

下图将自然语言响应类型与其具体代码实体类对应起来。

标题："Model Response Block Association"
```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        NL_RESP["ChatResponse" / "StreamingAccumulator"]
    end

    subgraph "CodeEntitySpace"
        CR["ChatResponse"] --> C1["src/agentscope/model/_model_response.py"]
        TB["TextBlock"] --> B1["src/agentscope/message/_text_block.py"]
        TH["ThinkingBlock"] --> B2["src/agentscope/message/_thinking_block.py"]
        TC["ToolCallBlock"] --> B3["src/agentscope/message/_tool_call_block.py"]
        DB["DataBlock"] --> B4["src/agentscope/message/_data_block.py"]
    end
    
    NL_RESP -.-> CR
    CR -- "contains list of" --> TB
    CR -- "contains list of" --> TH
    CR -- "contains list of" --> TC
    CR -- "contains list of" --> DB
```

来源：[src/agentscope/model/_model_response.py:14-14]()、[src/agentscope/model/_utils.py:199-204]()、[src/agentscope/model/_base.py:23-30]()

### 流式传输、结构化输出与工具调用

AgentScope 在各提供方之间支持高级模型功能：
- **流式执行**：通过 `_StreamAccumulator` 累积分块，同时转发增量 [src/agentscope/model/_utils.py:199-204]()。
- **结构化输出**：依据 Pydantic 模型验证输出，并自动生成 schema 和处理错误 [src/agentscope/model/_base.py:123-132]()。`_get_structured_output_fallback_exceptions` 方法 [src/agentscope/model/_base.py:123-132]() 允许提供方声明会触发结构化输出回退策略的异常 [tests/model_base_test.py:53-57]()。
- **工具调用**：可通过 `ToolChoice` 模式（`auto`、`none`、`required`）配置，并自动修复 JSON 参数 [src/agentscope/model/_base.py:31-33]()。

详细信息请参阅[流式传输、结构化输出与工具调用](#3.6)。

来源：[src/agentscope/model/_base.py:31-204]()、[tests/model_base_test.py:53-57]()

## 嵌入、TTS、分类器、路由与 ASR

除核心对话补全外，AgentScope 还提供用于嵌入、语音合成、分类、语音识别和运行时模型选择的集成子系统：

- **嵌入模型**：`EmbeddingModelBase` 为跨提供方的文本和多模态内容提供向量表示，并支持缓存和 RAG。详细信息请参阅[嵌入模型](#3.7)。
- **文本转语音（TTS）模型**：`TTSModelBase` 和 `TTSMiddleware` 将语音合成（DashScope/CosyVoice、OpenAI、Gemini）集成到智能体流水线中。详细信息请参阅[文本转语音（TTS）模型](#3.8)。
- **分类器模型**：`agentscope.classifier` 包定义了 `ClassifierModelBase`、问题类型（`BinaryQuestion`、`ChoiceQuestion`、`ScoreQuestion`、`BinaryCriteria`）以及 `JevClassifierModel` 等实现。详细信息请参阅[分类器模型](#3.9)。
- **模型路由**：`ModelRouterMiddleware` 和 `ChatModelCandidate` 支持按请求动态选择模型、回退链以及应用层模型服务。详细信息请参阅[模型路由](#3.10)。
- **语音识别（ASR）模型**：`agentscope.asr` 包定义了 `ASRModelBase`、`ASRResponse` 以及转录模型集成。详细信息请参阅[语音识别（ASR）模型](#3.11)。

来源：[src/agentscope/model/_base.py:37-38]()

---
