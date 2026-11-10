# 消息格式化器

## 目的与范围

消息格式化器将 AgentScope 内部的 `Msg` 对象转换为各提供方特定的 API 格式。它们在 AgentScope 的多模态消息协议（`Msg`、`DataBlock`、`TextBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`）与外部 LLM 服务的 JSON 载荷约定之间架起桥梁。

主要职责包括：
- **格式转换**：将消息块转换为 API 特定的 schema（例如 OpenAI content parts、Gemini `parts`、Anthropic `content` 块）`[src/agentscope/formatter/_openai_formatter.py:30-78]`、`[src/agentscope/formatter/_gemini_formatter.py:32-62]`、`[src/agentscope/formatter/_anthropic_formatter.py:33-124]`。
- **上下文截断**：使用 token 计数与 FIFO 截断策略管理上下文窗口限制 `[src/agentscope/formatter/_truncated_formatter_base.py:18-82]`。
- **多智能体历史扁平化**：通过 `<history>` 标签与提示词前缀，将多智能体对话历史合并为标准 user-assistant 聊天 API `[src/agentscope/formatter/_formatter_base.py:20-46]`。
- **多模态处理**：将 `DataBlock` 来源（URL、base64 字符串、本地 `file://` URI）处理为内联 data URI 或多部分载荷 `[src/agentscope/formatter/_openai_formatter.py:80-121]`、`[src/agentscope/formatter/_gemini_formatter.py:64-110]`。

来源：`[src/agentscope/formatter/_formatter_base.py:20-46]`、`[src/agentscope/formatter/_truncated_formatter_base.py:18-51]`

---

## 格式化器架构

AgentScope 实现了一个类层次结构，以 `FormatterBase` 为根，并由 `TruncatedFormatterBase` 扩展。

### 格式化器层次结构

标题："MessageFormatterClassHierarchy"
```mermaid
graph TB
    subgraph BaseAbstractions["Base Abstractions"]
    FormatterBase["FormatterBase"]
    TruncatedFormatterBase["TruncatedFormatterBase"]
    end
    
    subgraph ChatFormatterImplementations["Chat Formatter Implementations"]
    OpenAIChatFormatter["OpenAIChatFormatter"]
    OpenAIResponseFormatter["OpenAIResponseFormatter"]
    DashScopeChatFormatter["DashScopeChatFormatter"]
    AnthropicChatFormatter["AnthropicChatFormatter"]
    GeminiChatFormatter["GeminiChatFormatter"]
    OllamaChatFormatter["OllamaChatFormatter"]
    MoonshotChatFormatter["MoonshotChatFormatter"]
    DeepSeekChatFormatter["DeepSeekChatFormatter"]
    VolcengineChatFormatter["VolcengineChatFormatter"]
    XAIChatFormatter["XAIChatFormatter"]
    end
    
    subgraph MultiAgentFormatterImplementations["Multi-Agent Formatter Implementations"]
    OpenAIMultiAgentFormatter["OpenAIMultiAgentFormatter"]
    DashScopeMultiAgentFormatter["DashScopeMultiAgentFormatter"]
    AnthropicMultiAgentFormatter["AnthropicMultiAgentFormatter"]
    GeminiMultiAgentFormatter["GeminiMultiAgentFormatter"]
    OllamaMultiAgentFormatter["OllamaMultiAgentFormatter"]
    MoonshotMultiAgentFormatter["MoonshotMultiAgentFormatter"]
    DeepSeekMultiAgentFormatter["DeepSeekMultiAgentFormatter"]
    VolcengineMultiAgentFormatter["VolcengineMultiAgentFormatter"]
    XAIMultiAgentFormatter["XAIMultiAgentFormatter"]
    end
    
    FormatterBase --> TruncatedFormatterBase
    TruncatedFormatterBase --> OpenAIChatFormatter
    TruncatedFormatterBase --> OpenAIResponseFormatter
    TruncatedFormatterBase --> DashScopeChatFormatter
    TruncatedFormatterBase --> AnthropicChatFormatter
    TruncatedFormatterBase --> GeminiChatFormatter
    TruncatedFormatterBase --> OllamaChatFormatter
    TruncatedFormatterBase --> MoonshotChatFormatter
    TruncatedFormatterBase --> DeepSeekChatFormatter
    TruncatedFormatterBase --> VolcengineChatFormatter
    TruncatedFormatterBase --> XAIChatFormatter
    
    TruncatedFormatterBase --> OpenAIMultiAgentFormatter
    TruncatedFormatterBase --> DashScopeMultiAgentFormatter
    TruncatedFormatterBase --> AnthropicMultiAgentFormatter
    TruncatedFormatterBase --> GeminiMultiAgentFormatter
    TruncatedFormatterBase --> OllamaMultiAgentFormatter
    TruncatedFormatterBase --> MoonshotMultiAgentFormatter
    TruncatedFormatterBase --> DeepSeekMultiAgentFormatter
    TruncatedFormatterBase --> VolcengineMultiAgentFormatter
    TruncatedFormatterBase --> XAIMultiAgentFormatter
```
来源：`src/agentscope/formatter/_formatter_base.py`、`src/agentscope/formatter/_truncated_formatter_base.py`、`src/agentscope/formatter/_openai_formatter.py`、`src/agentscope/formatter/_dashscope_formatter.py`、`src/agentscope/formatter/_anthropic_formatter.py`、`src/agentscope/formatter/_gemini_formatter.py`、`src/agentscope/formatter/_ollama_formatter.py`、`src/agentscope/formatter/_moonshot_formatter.py`、`src/agentscope/formatter/_deepseek_formatter.py`、`src/agentscope/formatter/_volcengine_formatter.py`、`src/agentscope/formatter/_xai_formatter.py`

### 基类职责

| 类 | 位置 | 关键功能 |
|-------|----------|-------------------|
| `FormatterBase` | `src/agentscope/formatter/_formatter_base.py` | 定义抽象 `format(msgs)` 接口、通过 `assert_list_of_msgs()` 进行输入校验，以及用于纯文本工具回退的 `convert_tool_result_to_string()` `[src/agentscope/formatter/_formatter_base.py:20-173]`。 |
| `TruncatedFormatterBase` | `src/agentscope/formatter/_truncated_formatter_base.py` | 在提供方特定序列化之前，集成 token 上限强制执行与 FIFO 消息丢弃 `[src/agentscope/formatter/_truncated_formatter_base.py:18-112]`。 |

来源：`[src/agentscope/formatter/_formatter_base.py:20-173]`、`[src/agentscope/formatter/_truncated_formatter_base.py:18-112]`

---

## 格式化器模式：Chat 与 Multi-Agent

格式化器根据其运行于单智能体聊天场景还是多智能体团队环境，以不同方式处理对话结构。

### ChatFormatter 模式
为参与者严格限定为用户与助手的单智能体聊天场景而设计 `[src/agentscope/formatter/_openai_formatter.py:189-193]`。
- **角色映射**：将 `Msg.role` 直接映射为 API 角色（`user`、`assistant`、`system`）`[src/agentscope/formatter/_openai_formatter.py:189-217]`。
- **块迭代**：按顺序处理内容块（`TextBlock`、`DataBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`）`[src/agentscope/formatter/_anthropic_formatter.py:33-172]`。

### MultiAgentFormatter 模式
为消息来自不同命名智能体的多智能体场景而设计。
- **历史合并**：将对等智能体的消息扁平化为统一的 `user` 角色载荷，并封装在 XML `<history>` 标签内 `[tests/formatter_ollama_test.py:127-162]`。
- **提示词前缀**：注入 `conversation_history_prompt`，为 LLM 提供角色与身份上下文 `[tests/formatter_ollama_test.py:31-35]`。

标题："ChatVsMultiAgentBridgeSpace"
```mermaid
graph TB
    subgraph NaturalLanguageSpace["Natural Language Space"]
    MsgUser["Msg(role='user',content='Hello')"]
    MsgAgentA["Msg(role='agentA',content='Hi')"]
    MsgAgentB["Msg(role='agentB',content='Hey')"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
    ChatF["ChatFormatter.format()"]
    MultiF["MultiAgentFormatter.format()"]
    Flatten["_flatten_history_with_tags()"]
    end

    MsgUser --> ChatF
    MsgAgentA --> MultiF
    MsgAgentB --> MultiF
    MultiF --> Flatten
```
来源：`[src/agentscope/formatter/_formatter_base.py:20-46]`、`[tests/formatter_ollama_test.py:31-162]`

---

## 面向 ReAct 的格式化逻辑

格式化器在 ReAct 智能体执行期间序列化交错的推理、工具调用与执行输出。

### 消息序列处理

`TruncatedFormatterBase` 将对话历史切分为：
1. **系统提示词**：初始化指令 `[src/agentscope/formatter/_truncated_formatter_base.py:84-88]`。
2. **对话轮次**：用户请求与智能体响应 `[src/agentscope/formatter/_truncated_formatter_base.py:90-94]`。
3. **工具序列**：`ToolCallBlock` 对象与对应的 `ToolResultBlock` 条目配对 `[src/agentscope/formatter/_truncated_formatter_base.py:96-103]`。

标题："ReActMessageMappingToCodeEntities"
```mermaid
graph TB
    subgraph NaturalLanguageSpace["Natural Language Space"]
    M1["Msg(role='system',content='You are...')"]
    M2["Msg(role='user',content='Search for...')"]
    M3["Msg(role='assistant',content=[ToolCallBlock])"]
    M4["Msg(role='assistant',content=[ToolResultBlock])"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
    FBase["TruncatedFormatterBase._format()"]
    FBlock["_format_agent_message()"]
    FTool["_format_tool_sequence()"]
    FSystem["_format_system_message()"]
    end

    M1 --> FSystem
    M2 --> FBlock
    M3 & M4 --> FTool
    FSystem & FBlock & FTool --> FBase
```
来源：`[src/agentscope/formatter/_truncated_formatter_base.py:84-112]`、`[src/agentscope/formatter/_openai_formatter.py:203-217]`

---

## 提供方特定实现

### OpenAI 与 OpenAIResponse 格式化器
- **OpenAIChatFormatter**：使用 `image_url` 与 `input_audio` 类型格式化多模态内容。本地 `file://` URL 会被加载并进行 base64 编码；远程 URL 则原样传递 `[src/agentscope/formatter/_openai_formatter.py:80-121]`。音频输入支持 `wav` 与 `mp3` 格式 `[src/agentscope/formatter/_openai_formatter.py:139-150]`。
- **OpenAIResponseFormatter**：面向 OpenAI 的 Responses API（`o3`、`o4-mini`），将 `TextBlock` 映射为 `input_text`/`output_text`，并通过 `reasoning_item_id` 保留 `ThinkingBlock` 元数据 `[src/agentscope/formatter/_openai_response_formatter.py:169-174]`。

来源：`[src/agentscope/formatter/_openai_formatter.py:27-184]`、`src/agentscope/formatter/_openai_response_formatter.py`

### DashScope 格式化器
在 OpenAI 兼容规范的基础上扩展了 `video_url` 支持与 `application/x-thinking` 推理内容集成 `[src/agentscope/formatter/_dashscope_formatter.py:27-62]`、`[src/agentscope/formatter/_dashscope_formatter.py:144-170]`。

来源：`[src/agentscope/formatter/_dashscope_formatter.py:27-176]`

### Gemini 格式化器
每个消息字典使用 `parts` 列表结构 `[src/agentscope/formatter/_gemini_formatter.py:150-155]`。
- **思考**：用 `{"thought": True, "text": ...}` 标记推理内容，同时过滤掉空的推理部分 `[src/agentscope/formatter/_gemini_formatter.py:199-203]`。
- **工具结果**：将工具输出序列化为 `role="user"` 消息下的 `function_response` 部分 `[tests/formatter_gemini_test.py:111-167]`。

来源：`[src/agentscope/formatter/_gemini_formatter.py:28-203]`、`[tests/formatter_gemini_test.py:111-167]`

### Anthropic 格式化器
严格要求 `thinking` 块上带有加密签名；来自非 Anthropic 提供方的无签名思考块会被丢弃，以防止 API 校验错误 `[src/agentscope/formatter/_anthropic_formatter.py:85-124]`。
- **工具使用**：将 `ToolCallBlock` 序列化为 `tool_use` 元素，并通过 `_json_loads_with_repair` 修复字典形式的输入 `[src/agentscope/formatter/_anthropic_formatter.py:164-172]`。
- **角色强制**：处理 `ToolResultBlock` 序列时强制 `role="user"` `[src/agentscope/formatter/_anthropic_formatter.py:60-73]`。

来源：`[src/agentscope/formatter/_anthropic_formatter.py:28-172]`、`[tests/formatter_anthropic_test.py:150-174]`

### Ollama 格式化器
- **图像**：将二进制数据块限制为 base64 编码的图像 `[src/agentscope/formatter/_ollama_formatter.py:61-100]`。
- **工具调用**：将工具调用参数格式化为字典而非 JSON 字符串 `[tests/formatter_ollama_test.py:105-112]`。

来源：`[src/agentscope/formatter/_ollama_formatter.py:28-100]`、`[tests/formatter_ollama_test.py:88-168]`

### Moonshot 格式化器
- **OpenAI 兼容**：继承自 `_OpenAIFormatterBase` `[src/agentscope/formatter/_moonshot_formatter.py:63]`。
- **保留思考**：专门处理 `ThinkingBlock` 内容，将其放入 assistant 消息的 `reasoning_content` 字段，这对 Moonshot 在 `kimi-k2.6` 等模型中的 "Preserved Thinking" 特性至关重要 `[src/agentscope/formatter/_moonshot_formatter.py:141-143]`。
- **媒体处理**：将所有媒体（图像、视频）转换为 base64 data URI，必要时下载远程 URL，因为 Moonshot 的视觉 API 不接受原始远程 URL `[src/agentscope/formatter/_moonshot_formatter.py:27-60]`。

来源：`[src/agentscope/formatter/_moonshot_formatter.py:27-185]`、`[tests/formatter_moonshot_test.py:106-111]`

### DeepSeek 格式化器
- **OpenAI 兼容**：继承自 `_OpenAIFormatterBase` `src/agentscope/formatter/_deepseek_formatter.py`。
- **工具调用**：将工具调用参数格式化为字典而非 JSON 字符串 `src/agentscope/formatter/_deepseek_formatter.py`。

来源：`src/agentscope/formatter/_deepseek_formatter.py`、`tests/formatter_deepseek_test.py`

### Volcengine 格式化器
- **OpenAI 兼容**：继承自 `_OpenAIFormatterBase` `src/agentscope/formatter/_volcengine_formatter.py`。
- **工具调用**：将工具调用参数格式化为字典而非 JSON 字符串 `src/agentscope/formatter/_volcengine_formatter.py`。

来源：`src/agentscope/formatter/_volcengine_formatter.py`、`tests/formatter_volcengine_test.py`

### xAI 格式化器
- **Protobuf 输出**：与众不同地返回一组 `xai_sdk` protobuf `Message` 对象而非普通字典，可直接与 `xai_sdk` gRPC 客户端兼容 `[src/agentscope/formatter/_xai_formatter.py:121-146]`。
- **图像处理**：将 `DataBlock` 图像转换为 `xai_sdk.chat.image` 对象，同时处理 base64 与 URL 两种来源 `[src/agentscope/formatter/_xai_formatter.py:70-98]`。
- **思考/提示块**：静默跳过 `ThinkingBlock`，并通过将 `HintBlock` 的内容作为用户消息追加来处理它 `[src/agentscope/formatter/_xai_formatter.py:165-179]`。

来源：`[src/agentscope/formatter/_xai_formatter.py:10-190]`、`[tests/formatter_xai_test.py:35-108]`

---

## Token 截断与 FIFO 策略

为避免上下文窗口溢出，`TruncatedFormatterBase` 应用一套 FIFO 截断工作流。

### 截断流程

标题："ContextTruncationWorkflow"
```mermaid
graph LR
    subgraph TokenManagementSystem["Token Management System"]
    TCounter["TokenCounterBase.count()"]
    TBase["TruncatedFormatterBase.format()"]
    TLogic["_truncate()"]
    end
    
    TCounter --> TBase
    TBase -->|If Over Limit| TLogic
    TLogic -->|Remove Oldest Msg| TBase
    TBase -->|If Under Limit| Result["Final Provider Dict"]
```
来源：`[src/agentscope/formatter/_truncated_formatter_base.py:47-82]`、`[src/agentscope/formatter/_truncated_formatter_base.py:150-177]`

---
