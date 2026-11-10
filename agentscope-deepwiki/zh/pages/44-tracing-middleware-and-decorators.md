# 追踪中间件与装饰器

本页介绍 AgentScope 2.0 中 OpenTelemetry（OTel）链路追踪的实现细节。文中详述了 `TracingMiddleware`（`[src/agentscope/middleware/_tracing/_trace.py:117-132]()`）、它如何挂接到智能体生命周期方法（`MiddlewareBase` `[src/agentscope/middleware/_base.py:13-53]()`）、辅助工具（`[src/agentscope/middleware/_tracing/_utils.py:15-87]()`）、属性提取器（`[src/agentscope/middleware/_tracing/_extractor.py:2-106]()`）以及约定（`[src/agentscope/middleware/_tracing/_attributes.py:8-154]()`）。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132](), [src/agentscope/middleware/_base.py:13-53](), [src/agentscope/middleware/_tracing/_extractor.py:2-106](), [src/agentscope/middleware/_tracing/_attributes.py:8-154](), [src/agentscope/middleware/_tracing/_utils.py:15-87]()`

---

## 1. 链路追踪架构与中间件挂载点

`TracingMiddleware` 在 `MiddlewareBase` 定义的智能体生命周期的多个挂载点上拦截执行，尤其是 `on_reply`（`[src/agentscope/middleware/_tracing/_trace.py:137-142]()`）。在执行任何追踪操作之前，它会通过 `_check_tracing_enabled()` 检查是否已初始化 OTel SDK 的 `TracerProvider`（`[src/agentscope/middleware/_tracing/_trace.py:59-70]()`）。若未启用，则以最小开销直接短路到 `next_handler`（`[src/agentscope/middleware/_tracing/_trace.py:143-146]()`）。

```mermaid
graph TD
    Agent["Agent.reply()"] --> TracingMid["TracingMiddleware"]

    subgraph "MiddlewareHookPoints"
        OnReply["on_reply"]
        OnReasoning["on_reasoning"]
        OnModel["on_model_call"]
        OnActing["on_acting"]
    end

    subgraph "OpenTelemetrySDK"
        Tracer["_get_tracer()"]
        Span["otel_trace.Span"]
    end

    TracingMid --> OnReply
    TracingMid --> OnReasoning
    TracingMid --> OnModel
    TracingMid --> OnActing

    OnReply --> Tracer
    OnModel --> Tracer
    OnActing --> Tracer
    Tracer --> Span
```
*图 1：连接智能体调用与 OpenTelemetry span 的追踪中间件挂接流程。*

Sources: `[src/agentscope/middleware/_tracing/_trace.py:59-146](), [src/agentscope/middleware/_base.py:13-53]()`

---

## 2. 属性提取与语义

属性提取子系统（`[src/agentscope/middleware/_tracing/_extractor.py:2-635]()`）将 AgentScope 数据结构（例如 `ChatModelBase`、`ChatResponse`、`Msg` 和 `Toolkit`）映射到 OpenTelemetry GenAI 语义约定（`[src/agentscope/middleware/_tracing/_attributes.py:8-154]()`）。
- `_get_provider_name()` 通过检查类名，并将 `base_url` 模式与 `_BASE_URL_PROVIDER_MAP` 比对，来确定提供方（例如 `openai`、`dashscope`、`volcengine`）（`[src/agentscope/middleware/_tracing/_extractor.py:38-105]()`）。
- `_get_llm_request_attributes()` 提取 temperature、top_p、max_tokens 等参数，以及通过 `_get_tool_definitions()` 扁平化后的工具定义（`[src/agentscope/middleware/_tracing/_extractor.py:108-164](), [src/agentscope/middleware/_tracing/_extractor.py:170-191]()`）。
- `_convert_block_to_part()` 将内容块（`TextBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`、`DataBlock`）转换为标准化的 OTel GenAI part 格式（`[src/agentscope/middleware/_tracing/_converter.py:63-121]()`）。

```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        ChatModel["ChatModelBase"]
        ChatResp["ChatResponse"]
        ContentBlock["ContentBlock"]
    end

    subgraph "CodeEntitySpace"
        ProviderName["_get_provider_name()"]
        ReqAttrs["_get_llm_request_attributes()"]
        RespAttrs["_get_llm_response_attributes()"]
        PartConv["_convert_block_to_part()"]
        Attrs["SpanAttributes"]
    end

    ChatModel --> ProviderName
    ChatModel --> ReqAttrs
    ChatResp --> RespAttrs
    ContentBlock --> PartConv
    ReqAttrs --> Attrs
    RespAttrs --> Attrs
    PartConv --> Attrs
```
*图 2：将领域模型对象桥接到 OpenTelemetry 属性。*

Sources: `[src/agentscope/middleware/_tracing/_extractor.py:38-191](), [src/agentscope/middleware/_tracing/_converter.py:63-121](), [src/agentscope/middleware/_tracing/_attributes.py:8-154]()`

---

## 3. 处理外部执行与 HITL

当智能体因人机协同确认（`RequireUserConfirmEvent`）或外部工具执行（`RequireExternalExecutionEvent`）而暂停时，`TracingMiddleware` 会将待处理的工具列表捕获为属性（`AGENTSCOPE_HITL_PENDING_TOOLS`、`AGENTSCOPE_EXTERNAL_EXECUTION_PENDING_TOOLS`）（`[src/agentscope/middleware/_tracing/_attributes.py:123-137]()`）。当 `ExternalExecutionResultEvent` 等恢复事件到达时，会创建合成的 `execute_tool` span 来记录外部执行（`[src/agentscope/middleware/_tracing/_trace.py:173-197]()`）。`AGENTSCOPE_IS_EXTERNAL_EXECUTION` 属性（`[src/agentscope/middleware/_tracing/_attributes.py:147-152]()`）用于标记这些 span。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:173-197](), [src/agentscope/middleware/_tracing/_attributes.py:123-152]()`

---

## 4. 流式响应与异步生成器

对于流式 LLM 调用和工具执行，`_trace_async_generator_wrapper()` 拦截 `AsyncGenerator` 流（`[src/agentscope/middleware/_tracing/_trace.py:86-111]()`）。它遍历各个 chunk，保留最后一个 chunk 以便通过 `_get_llm_response_attributes()` 提取用量和结束原因，设置 span 状态（`StatusCode.OK`），或在发生错误时记录异常（`_set_span_error_status()`）（`[src/agentscope/middleware/_tracing/_trace.py:79-110]()`）。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:79-111]()`

---

## 5. 序列化工具

`_utils.py` 模块提供 `_serialize_to_str()` 和 `_to_serializable()`，可安全地将复杂 Python 对象、Pydantic 模型、枚举和时间戳格式化为适合 OpenTelemetry span 属性的 JSON 字符串（`[src/agentscope/middleware/_tracing/_utils.py:15-87]()`）。

Sources: `[src/agentscope/middleware/_tracing/_utils.py:15-87]()`

---

## 6. 为自定义组件与中间件埋点

要为自定义智能体组件埋点或编写自定义中间件，请继承 `MiddlewareBase`（`[src/agentscope/middleware/_base.py:13-53]()`），实现所需的钩子方法（例如 `on_reasoning`、`on_acting`），并使用 `_get_tracer()`（`[src/agentscope/middleware/_tracing/_setup.py:11-19]()`）启动自定义 span 并设置语义属性。

```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        CustomOp["CustomAgentOperation"]
        AgentHook["CustomMiddlewareHook"]
    end

    subgraph "CodeEntitySpace"
        BaseClass["MiddlewareBase"]
        HookImpl["on_reasoning() / on_acting()"]
        Tracer["_get_tracer()"]
        CustomSpan["Span"]
    end

    CustomOp --> AgentHook
    AgentHook --> BaseClass
    BaseClass --> HookImpl
    HookImpl --> Tracer
    Tracer --> CustomSpan
```
*图 3：将自定义智能体操作桥接到 OpenTelemetry 埋点实体。*

Sources: `[src/agentscope/middleware/_base.py:13-53](), [src/agentscope/middleware/_tracing/_setup.py:11-19](), [src/agentscope/middleware/_tracing/_trace.py:117-132]()`

---
