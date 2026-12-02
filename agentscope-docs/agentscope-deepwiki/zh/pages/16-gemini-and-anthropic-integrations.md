# Gemini 与 Anthropic 集成

本页详细介绍 AgentScope 2.0 中 Google Gemini、Anthropic Claude 和 Ollama 对话模型的技术实现与架构。内容涵盖各提供方特有的机制，包括 Gemini 的 JSON schema 清理和思考部分转换、Anthropic 基于事件的流式传输和思考签名，以及 Ollama 的本地异步客户端执行。

---

## 1. Gemini 集成（`GeminiChatModel`）

Gemini 集成通过 `GeminiChatModel` 依赖 `google-genai` SDK [src/agentscope/model/_gemini/_model.py:143]()，在 AgentScope 基于块的消息格式与 Gemini 基于 part 的内容结构之间进行转换。

### 架构与数据流

标题："Gemini Message and Schema Processing"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        NL["MsgObjects"]
    end
    
    subgraph "CodeEntitySpace"
        NL --> FM["GeminiChatFormatter.format"]
        FM --> FS["_flatten_json_schema"]
        FS --> SZ["_sanitize_schema_for_gemini"]
        SZ --> CA["GeminiChatModel._call_api"]
        CA --> GC["google.genai.Client"]
    end
    
    subgraph "GeminiAPISpace"
        GC --> RES["GenerateContentResponse"]
        RES --> PS["GeminiChatModel._parse_stream_response"]
        RES --> PC["GeminiChatModel._parse_completion_response"]
    end
    
    PS --> CR["ChatResponse"]
    PC --> CR
```
来源：[src/agentscope/model/_gemini/_model.py:143-284]()、[src/agentscope/_utils/_common.py:11]()

### 关键实现细节

- **JSON Schema 展平**：Gemini 工具声明不支持 `$defs` 或 `$ref` schema。`_flatten_json_schema` 工具函数 [src/agentscope/_utils/_common.py:11]() 会内联解析这些定义。
- **Schema 清理**：`_sanitize_schema_for_gemini` 函数 [src/agentscope/model/_gemini/_model.py:33-140]() 通过移除 `$schema` 和 `additionalProperties` [src/agentscope/model/_gemini/_model.py:97]()、将 `const` 关键字转换为单值 `enum` 数组 [src/agentscope/model/_gemini/_model.py:101-103]()，以及简化可空类型数组或 `anyOf` 联合类型 [src/agentscope/model/_gemini/_model.py:106-123]() 来清理 schema。
- **思考模式**：通过 `GeminiChatModel.Parameters` 中的 `thinking_enable` 和 `thinking_budget` 配置 [src/agentscope/model/_gemini/_model.py:156-167]()。API 返回的推理片段会直接映射到 `ThinkingBlock` 实例 [src/agentscope/message:16]() [tests/model_gemini_test.py:41-59]()。
- **工具调用**：工具定义通过 `_format_tools` 进行格式化 [src/agentscope/model/_gemini/_model.py:284]()，传入的函数调用会被解析为 `ToolCallBlock` 对象 [tests/model_gemini_test.py:154-187]()。

来源：[src/agentscope/model/_gemini/_model.py:33-284]()、[src/agentscope/_utils/_common.py:11]()、[tests/model_gemini_test.py:41-187]()

---

## 2. Anthropic 集成（`AnthropicChatModel`）

Anthropic 集成通过 `AnthropicChatModel` [src/agentscope/model/_anthropic/_model.py:27]() 连接 Claude 模型系列，实现扩展思考、事件驱动的流式传输和提示缓存跟踪。

### 架构与数据流

标题："Anthropic Message Processing Flow"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["MsgObjects"]
    end

    subgraph "CodeEntitySpace"
        NL --> FM["AnthropicChatFormatter.format"]
        FM --> PM["AnthropicChatModel._format_messages"]
        PM --> CL["anthropic.AsyncAnthropic"]
    end

    subgraph "AnthropicAPISpace"
        CL --> ES["EventStream"]
        ES --> PSR["AnthropicChatModel._parse_stream_response"]
        ES --> PCR["AnthropicChatModel._parse_completion_response"]
    end

    PSR --> TB["ThinkingBlockWithSignature"]
    PSR --> TX["TextBlock"]
    PSR --> TC["ToolCallBlock"]
```
来源：[src/agentscope/model/_anthropic/_model.py:27-230]()

### 关键实现细节

- **系统提示分离**：Anthropic 要求将系统指令作为单独的顶层参数，而不是交错在消息角色中。`AnthropicChatModel` 在格式化期间隔离系统消息 [src/agentscope/model/_anthropic/_model.py:230]()。
- **扩展思考控制**：支持 `thinking_mode`（`adaptive`、`enabled`、`disabled`）、`thinking_display` 和 `reasoning_effort` [src/agentscope/model/_anthropic/_model.py:59-96]()。验证逻辑确保 `max_tokens` 能容纳配置的思考预算 [src/agentscope/model/_anthropic/_model.py:215-224]()。
- **思考签名**：在 `ThinkingBlock` 元素上保留加密 `signature` 属性，以保持多轮推理的连续性 [tests/model_anthropic_test.py:51]() [tests/model_anthropic_test.py:198]()。
- **缓存跟踪**：通过 `ChatUsage` 捕获提示缓存指标（`cache_read_input_tokens` 和 `cache_creation_input_tokens`）[src/agentscope/model/_model_usage.py:20-21]() [tests/model_anthropic_test.py:73-74]()。
- **事件驱动流式传输**：解析 `message_start`、`content_block_start`、`content_block_delta` 和 `message_delta` 等事件中的流式增量 [tests/model_anthropic_test.py:6-7]()。

来源：[src/agentscope/model/_anthropic/_model.py:27-230]()、[tests/model_anthropic_test.py:6-198]()

---

## 3. Ollama 集成（`OllamaChatModel`）

`OllamaChatModel` [src/agentscope/model/_ollama/_model.py:25]() 通过 `ollama` Python 包与本地托管的开放权重模型交互。

### 实现与特性

- **参数映射**：将 `max_tokens` 等标准配置字段转换为 Ollama 的 `num_predict` 选项，同时转换 `temperature` 和 `thinking_enable` [src/agentscope/model/_ollama/_model.py:31-43]()。
- **思考与推理**：在 `client.chat` 执行期间为 DeepSeek-R1 等支持推理的模型配置推理标志（`think`）[src/agentscope/model/_ollama/_model.py:176]()。
- **工具执行**：将模型工具调用解析为 `ToolCallBlock` 实例，并原生接受字典形式的参数 [src/agentscope/message:15]() [tests/model_ollama_test.py:51-52]()。
- **异步流式传输**：利用 `ollama.AsyncClient` 迭代器逐步流式传输并聚合响应 [src/agentscope/model/_ollama/_model.py:114]() [src/agentscope/model/_ollama/_model.py:189]()。

来源：[src/agentscope/model/_ollama/_model.py:25-191]()、[tests/model_ollama_test.py:51-52]()

---

## 4. 提供方功能矩阵

| 特性 | Gemini（`GeminiChatModel`） | Anthropic（`AnthropicChatModel`） | Ollama（`OllamaChatModel`） |
| :--- | :--- | :--- | :--- |
| **思考块** | `thought: true` part [tests/model_gemini_test.py:50]() | `thinking` block + `signature` [tests/model_anthropic_test.py:50-51]() | `think: true` flag [src/agentscope/model/_ollama/_model.py:176]() |
| **流式传输机制** | 异步迭代器 [tests/model_gemini_test.py:111]() | 基于事件 [tests/model_anthropic_test.py:6]() | 异步迭代器 [tests/model_ollama_test.py:101]() |
| **系统提示处理** | 内容部分 / 配置 | 顶层参数 [src/agentscope/model/_anthropic/_model.py:230]() | 系统角色消息 |
| **工具选择模式** | `tool_config` [src/agentscope/model/_gemini/_model.py:284]() | `tool_choice` 参数 [src/agentscope/model/_anthropic/_model.py:228]() | `tools` 列表参数 [src/agentscope/model/_ollama/_model.py:183]() |

来源：[src/agentscope/model/_gemini/_model.py:143-284]()、[src/agentscope/model/_anthropic/_model.py:27-230]()、[src/agentscope/model/_ollama/_model.py:25-191]()、[tests/model_gemini_test.py:50-111]()、[tests/model_anthropic_test.py:6-51]()

---
