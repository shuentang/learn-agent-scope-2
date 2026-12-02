# OpenTelemetry 集成

## 目的与范围
本页介绍 AgentScope 2.0 中的 OpenTelemetry（OTel）集成，详细说明链路追踪初始化（`_setup.py`）、OTLP 配置、支持的后端、通过 `_converter.py` 进行的 span 属性映射、`_attributes.py` 中的语义约定，以及通过 `_extractor.py` 实现的上下文传播 [src/agentscope/middleware/_tracing/_trace.py:116-131]()。它为在智能体、模型、工具和格式化器之间捕获执行流程提供了技术参考。

Sources: [src/agentscope/middleware/_tracing/_trace.py:116-131]()

---

## 链路追踪架构与初始化（`_setup.py` 与 `_trace.py`）

AgentScope 主要通过 `TracingMiddleware` 实现分布式链路追踪，该中间件挂接到智能体回复、模型调用和工具执行的生命周期上 [src/agentscope/middleware/_tracing/_trace.py:117-132]()。

初始化与追踪器获取由 `_setup.py` 中的 `_get_tracer()` 负责，它使用框架版本获取名为 `"agentscope"` 的 OTel 追踪器 [src/agentscope/middleware/_tracing/_setup.py:11-19]()。在发出 span 之前，中间件会通过 `_check_tracing_enabled()` 检查是否有真实的 SDK `TracerProvider` 处于活动状态，从而确保在未配置链路追踪时不产生额外开销 [src/agentscope/middleware/_tracing/_trace.py:59-71]()。

### 链路追踪系统数据流与代码实体

```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        AgentReply["Agent Reply Phase"]
        ModelCall["Model Inference Phase"]
        ToolExec["Tool Execution Phase"]
    end
    
    subgraph "CodeEntitySpace"
        TM["TracingMiddleware<br/>src/agentscope/middleware/_tracing/_trace.py"]
        Extractor["_get_llm_request_attributes<br/>src/agentscope/middleware/_tracing/_extractor.py"]
        Converter["_convert_block_to_part<br/>src/agentscope/middleware/_tracing/_converter.py"]
        TracerSetup["_get_tracer<br/>src/agentscope/middleware/_tracing/_setup.py"]
    end

    AgentReply --> TM
    ModelCall --> TM
    ToolExec --> TM
    
    TM --> Extractor
    Extractor --> Converter
    TM --> TracerSetup
    TracerSetup --> Tracer["Tracer agentscope"]
    Tracer --> Span["Span"]
    Span --> Exporter["OTLPSpanExporter"]
```
Sources: [src/agentscope/middleware/_tracing/_setup.py:11-19](), [src/agentscope/middleware/_tracing/_trace.py:59-132](), [src/agentscope/middleware/_tracing/_extractor.py:1-191](), [src/agentscope/middleware/_tracing/_converter.py:1-121]()

### 关键实现机制
- **追踪器获取**：`_get_tracer()` 以正确的包版本实例化或获取 OTel 追踪器 [src/agentscope/middleware/_tracing/_setup.py:11-19]()。
- **异步生成器包装**：流式 LLM 响应由 `_trace_async_generator_wrapper()` 拦截，它在结束 span 之前从最后产出的 chunk 中捕获 token 用量和响应属性 [src/agentscope/middleware/_tracing/_trace.py:86-111]()。
- **外部执行追踪**：为外部执行的工具（例如通过 `ExternalExecutionResultEvent` 执行）生成合成的 `execute_tool` span，并标记 `AGENTSCOPE_IS_EXTERNAL_EXECUTION` [src/agentscope/middleware/_tracing/_trace.py:173-197]()。

Sources: [src/agentscope/middleware/_tracing/_setup.py:11-19](), [src/agentscope/middleware/_tracing/_trace.py:59-111](), [src/agentscope/middleware/_tracing/_trace.py:173-197]()

---

## 语义约定与支持的后端（`_attributes.py`）

AgentScope 遵循 OpenTelemetry GenAI 语义约定，并辅以针对人机协同（HITL）和缓存指标的框架专属属性 [src/agentscope/middleware/_tracing/_attributes.py:8-154]()。

### Span 属性参考
`SpanAttributes` 类定义了请求、响应、用量和智能体元数据的映射键 [src/agentscope/middleware/_tracing/_attributes.py:8-154]()。

| 属性类别 | 常量 / 键 | 说明 |
|--------------------|----------------|-------------|
| **通用** | `SpanAttributes.GEN_AI_CONVERSATION_ID` | 映射到 AgentScope 的 `session_id` [src/agentscope/middleware/_tracing/_attributes.py:12-13]()。 |
| **请求** | `SpanAttributes.GEN_AI_REQUEST_MODEL` | 调用中使用的模型名称 [src/agentscope/middleware/_tracing/_attributes.py:22-23]()。 |
| **用量** | `SpanAttributes.GEN_AI_USAGE_INPUT_TOKENS` | 输入侧的 token 用量上报 [src/agentscope/middleware/_tracing/_attributes.py:65-66]()。 |
| **缓存用量** | `SpanAttributes.AGENTSCOPE_CACHE_INPUT_TOKENS` | 从提示词缓存中读取的 token 数 [src/agentscope/middleware/_tracing/_attributes.py:107-108]()。 |
| **AgentScope 专属** | `SpanAttributes.AGENTSCOPE_REPLY_ID` | 用于归组多步 HITL 或外部执行链的唯一 ID [src/agentscope/middleware/_tracing/_attributes.py:115-121]()。 |
| **HITL/外部执行** | `SpanAttributes.AGENTSCOPE_HITL_PENDING_TOOLS` | 等待人工确认的工具的 JSON 列表 [src/agentscope/middleware/_tracing/_attributes.py:123-128]()。 |

### 支持的后端与操作名称
支持的提供方通过 `ProviderNameValues` 枚举，包括 `DASHSCOPE`、`OLLAMA`、`DEEPSEEK`、`OPENAI`、`ANTHROPIC`、`GCP_GEMINI`、`MOONSHOT`、`MINIMAX`、`VOLCENGINE`、`AZURE_AI_OPENAI` 和 `AWS_BEDROCK` [src/agentscope/middleware/_tracing/_attributes.py:168-202]()。

span 被分为三种核心操作名称（`OperationNameValues`）：
- `chat`：LLM 模型交互 [src/agentscope/middleware/_tracing/_attributes.py:158-159]()。
- `invoke_agent`：高层的智能体 `reply` 执行 [src/agentscope/middleware/_tracing/_attributes.py:161-162]()。
- `execute_tool`：工具/函数执行 [src/agentscope/middleware/_tracing/_attributes.py:164-165]()。

Sources: [src/agentscope/middleware/_tracing/_attributes.py:8-202]()

---

## 属性映射与上下文传播（`_extractor.py`）

`_extractor.py` 模块从智能体、模型和工具中提取元数据，并将其映射为 OTel GenAI 属性 [src/agentscope/middleware/_tracing/_extractor.py:1-191]()。

### 关键提取函数
- **提供方解析**：`_get_provider_name()` 根据 `ChatModelBase` 实例的类名确定 LLM 提供方，并检查凭据中 `base_url` 的片段（例如 `api.openai.com`、`dashscope`、`generativelanguage.googleapis.com`），以便正确归属 OpenAI 兼容 API [src/agentscope/middleware/_tracing/_extractor.py:67-104]()。
- **工具定义序列化**：`_get_tool_definitions()` 将嵌套的工具 schema 转换为扁平、符合 OTel GenAI 规范的工具定义字符串 [src/agentscope/middleware/_tracing/_extractor.py:106-166]()。
- **通用属性**：`_get_common_attributes()` 将会话标识（`session_id`）注入 span 属性 [src/agentscope/middleware/_tracing/_extractor.py:49-64]()。

### 属性提取数据流与代码映射

```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        ProviderResolution["Provider Identification"]
        ToolSchema["Tool Definition Flattening"]
        SessionContext["Session Tracking"]
    end
    
    subgraph "CodeEntitySpace"
        ExtProv["_get_provider_name<br/>src/agentscope/middleware/_tracing/_extractor.py"]
        ExtTools["_get_tool_definitions<br/>src/agentscope/middleware/_tracing/_extractor.py"]
        ExtCommon["_get_common_attributes<br/>src/agentscope/middleware/_tracing/_extractor.py"]
        ModelInstance["ChatModelBase / Credential"]
        ToolList["tools list & tool_choice"]
        Session["session_id"]
    end

    ModelInstance --> ExtProv
    ToolList --> ExtTools
    Session --> ExtCommon
    ProviderResolution --> ExtProv
    ToolSchema --> ExtTools
    SessionContext --> ExtCommon
```
Sources: [src/agentscope/middleware/_tracing/_extractor.py:49-166]()

---

## Span 属性映射（`_converter.py`）

AgentScope 使用基于块的消息架构。`_converter.py` 模块将内部的 `ContentBlock` 子类映射为标准的 OTel GenAI part [src/agentscope/middleware/_tracing/_converter.py:1-121]()。

### 内容块转换
- `TextBlock` → `{"type": "text", "content": block.text}` [src/agentscope/middleware/_tracing/_converter.py:85-89]()。
- `ThinkingBlock` → `{"type": "reasoning", "content": block.thinking}` [src/agentscope/middleware/_tracing/_converter.py:90-94]()。
- `ToolCallBlock` → `{"type": "tool_call", "id": block.id, "name": block.name, "arguments": arguments}` [src/agentscope/middleware/_tracing/_converter.py:95-105]()。
- `ToolResultBlock` → `{"type": "tool_call_response", "id": block.id, "response": result}` [src/agentscope/middleware/_tracing/_converter.py:106-117]()。
- `DataBlock` → 通过 `_convert_media_block()` 转换为 `uri` 或 `blob` 形式的 part，并附带推导出的模态（`image`、`audio`、`video`）[src/agentscope/middleware/_tracing/_converter.py:24-61]()。

Sources: [src/agentscope/middleware/_tracing/_converter.py:24-121]()

---
