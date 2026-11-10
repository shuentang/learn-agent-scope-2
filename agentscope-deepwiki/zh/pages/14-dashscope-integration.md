# DashScope 集成

本页详细介绍 DashScope 模型适配器实现（`DashScopeChatModel`）[src/agentscope/model/_dashscope/_model.py:34-41]()，它提供与阿里云 DashScope API 的集成。该集成依赖 OpenAI 兼容端点（`compatible-mode/v1`），同时保留对 DashScope 特有功能的专门支持，例如深度思考（`thinking_enable`/`thinking_budget`）、多模态输入、带动态 WAV 头部的音频流式传输以及文本转语音（TTS）服务。

---

## 1. 概览与架构

`DashScopeChatModel` 类 [src/agentscope/model/_dashscope/_model.py:34-41]() 继承自 `ChatModelBase` [src/agentscope/model/_base.py:37-38]()，并初始化一个指向 DashScope 基础 URL 的底层 `openai.AsyncClient` [src/agentscope/model/_dashscope/_model.py:167-171]()。消息使用 `DashScopeChatFormatter` 进行格式化 [src/agentscope/model/_dashscope/_model.py:162-162]()，以匹配预期的 API 结构。

标题："DashScope Integration Architecture Bridge"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        Agent["AgentLoopAndIntent"]
        MsgObj["MsgObjects"]
    end

    subgraph "CodeEntitySpace"
        Formatter["DashScopeChatFormatter"]
        Model["DashScopeChatModel"]
        AsyncClient["openai.AsyncClient"]
        StreamParser["_parse_stream_response"]
        NonStreamParser["_parse_completion_response"]
        RespObj["ChatResponse"]
    end

    subgraph "ExternalCloudAPI"
        Endpoint["DashScopeCompatibleEndpoint"]
    end

    Agent --> MsgObj
    MsgObj --> Formatter
    Formatter --> Model
    Model --> AsyncClient
    AsyncClient --> Endpoint
    Endpoint --> StreamParser
    Endpoint --> NonStreamParser
    StreamParser --> RespObj
    NonStreamParser --> RespObj
    RespObj --> Agent
```
来源：[src/agentscope/model/_dashscope/_model.py:34-183]()

---

## 2. DashScopeCredential

DashScope 的身份验证和连接配置封装在 `DashScopeCredential` 中 [src/agentscope/credential/_dashscope.py:17-38]()。它管理 API 密钥和基础 URL 参数。

| 属性 | 默认值 | 说明 |
|-----------|---------------|-------------|
| `api_key` | 必填 | 包装为 `SecretStr` 的 DashScope API 密钥 [src/agentscope/credential/_dashscope.py:27-30]() |
| `base_url` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | OpenAI 兼容端点 URL [src/agentscope/credential/_dashscope.py:32-38]() |

`DashScopeCredential` 暴露工厂方法以实例化关联模型，包括 `DashScopeChatModel` [src/agentscope/credential/_dashscope.py:41-46]()、嵌入模型 [src/agentscope/credential/_dashscope.py:63-67]() 以及 TTS 模型变体 [src/agentscope/credential/_dashscope.py:48-61]()。

来源：[src/agentscope/credential/_dashscope.py:1-67]()、[src/agentscope/model/_dashscope/_model.py:16-16]()

---

## 3. 参数与思考模式

`DashScopeChatModel.Parameters` [src/agentscope/model/_dashscope/_model.py:43-110]() 定义了生成请求的可配置参数，支持扩展推理和语音输出。

### 参数摘要
- `max_tokens`：最大输出 token 限制 [src/agentscope/model/_dashscope/_model.py:46-51]()。
- `thinking_enable`：用于启用推理输出的布尔标志 [src/agentscope/model/_dashscope/_model.py:53-57]()。
- `thinking_budget`：专门分配给推理/思考的 token 预算 [src/agentscope/model/_dashscope/_model.py:59-64]()。
- `temperature`、`top_p`、`top_k`：标准采样控制参数 [src/agentscope/model/_dashscope/_model.py:66-88]()。
- `parallel_tool_calls`：启用并行工具调用 [src/agentscope/model/_dashscope/_model.py:90-94]()。
- `voice`：为 omni 风格模型配置语音输出 [src/agentscope/model/_dashscope/_model.py:96-109]()。

### API 调用注入
执行期间，`_call_api` 会检查这些参数。如果 `thinking_enable` 处于启用状态，它会将推理配置追加到请求载荷中。

来源：[src/agentscope/model/_dashscope/_model.py:43-264]()

---

## 4. 多模态与音频支持

`DashScopeChatModel` 通过 OpenAI 兼容 schema 支持多模态输入（图像、视频），并处理音频流式输出。

### 音频处理数据流
1. **输入**：`Msg` 对象携带一个包含 `Base64Source` 或 `URLSource` 的 `DataBlock`。
2. **格式化**：`DashScopeChatFormatter` 将这些媒体内容序列化到 API 载荷中。
3. **音频流式传输**：对于 omni 模型，`delta.audio` 中返回的音频二进制分块会被处理并转换为 `DataBlock` 实例。流式 WAV 头部通过 `_build_streaming_wav_header` 动态生成 [src/agentscope/_utils/_audio.py:47-74]()，以确保音频播放流符合规范。

来源：[src/agentscope/model/_dashscope/_model.py:11-23]()、[src/agentscope/_utils/_audio.py:47-74]()

---

## 5. 响应解析与流式传输

`DashScopeChatModel` 将非流式补全和异步流式响应解析为 AgentScope 的 `ChatResponse` 对象，并使用内部模型工具中定义的累积器类（`_AccTextBlock`、`_AccThinkingBlock`、`_AccToolCallBlock`、`_AccDataBlock`）[src/agentscope/model/_utils.py:22-202]()。

### 非流式解析
`_parse_completion_response` 将推理内容提取到 `ThinkingBlock`，将消息文本提取到 `TextBlock`。

### 流式解析
`_parse_stream_response` 遍历来自 `openai.AsyncStream` 的分块，累积推理内容、文本内容、工具调用和音频流。

标题："DashScope Response and Stream Accumulation Bridge"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        AgentPrompt["AgentPromptAndIntent"]
    end

    subgraph "CodeEntitySpace"
        Chunk["openai.AsyncStreamChunk"]
        CheckReasoning["delta.reasoning_content"]
        CheckContent["delta.content"]
        CheckTools["delta.tool_calls"]
        CheckAudio["delta.audio"]
        Think["_AccThinkingBlock"]
        Text["_AccTextBlock"]
        Tools["_AccToolCallBlock"]
        Audio["_AccDataBlock"]
    end

    AgentPrompt --> Chunk
    Chunk --> CheckReasoning --> Think
    Chunk --> CheckContent --> Text
    Chunk --> CheckTools --> Tools
    Chunk --> CheckAudio --> Audio
```
来源：[src/agentscope/model/_dashscope/_model.py:266-412]()、[src/agentscope/model/_utils.py:22-202]()

---

## 6. 用量跟踪

Token 使用情况通过 `ChatUsage` 报告，并附加到生成的 `ChatResponse` 中。DashScope 的使用统计会在 API 返回时映射提示 token、补全 token 和推理 token。

来源：[src/agentscope/model/_dashscope/_model.py:317-333]()

---

## 7. 文本转语音（TTS）子系统

DashScope 集成提供专门的文本转语音类，支持非实时和实时 WebSocket 流式传输：
1. `DashScopeTTSModel`：标准的非实时语音合成。
2. `DashScopeRealtimeTTSModel`：低延迟的 WebSocket 流式语音合成。
3. `DashScopeCosyVoiceTTSModel`：CosyVoice 系列集成，支持高级声音克隆和流式输出。

来源：[src/agentscope/credential/_dashscope.py:48-61]()

---
