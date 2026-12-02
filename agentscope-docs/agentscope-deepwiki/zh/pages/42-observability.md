# 可观测性

本页从高层概览 AgentScope 的监控与链路追踪能力。AgentScope 使用 OpenTelemetry（OTel）在分布式环境中跟踪智能体执行流程、调试推理循环并分析模型性能 [src/agentscope/middleware/_tracing/_trace.py:117-132]()。

深入的技术细节请参阅子页面：
- [OpenTelemetry 集成](#7.1) —— 链路追踪初始化、OTLP 配置、属性映射与语义约定。
- [追踪中间件与装饰器](#7.2) —— 中间件挂载点、辅助工具，以及自定义组件的埋点。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132]`, `[src/agentscope/middleware/_tracing/_attributes.py:8-154]`

## 可观测性子系统概览

AgentScope 的可观测性层依赖一套非侵入式中间件架构，它能够在不修改智能体核心逻辑的前提下采集执行指标。该子系统围绕标准化的 OpenTelemetry GenAI 语义约定构建 [src/agentscope/middleware/_tracing/_attributes.py:8-154]()，并通过 `TracingMiddleware` 将内部消息结构转换为可导出的遥测 span [src/agentscope/middleware/_tracing/_trace.py:117-132]()。

Title: "链路追踪组件架构"
```mermaid
graph TB
    subgraph "Natural_Language_Space"
        AgentReply["AgentReply"]
        ModelInteraction["ModelInteraction"]
        ToolExecution["ToolExecution"]
    end

    subgraph "Code_Entity_Space"
        TracingMiddleware["TracingMiddleware:_trace.py"]
        GetTracer["_setup.py:_get_tracer"]
        GetAttrs["_extractor.py:_get_llm_request_attributes"]
        ConvertPart["_converter.py:_convert_block_to_part"]
    end

    subgraph "OpenTelemetry_SDK"
        TracerProvider["TracerProvider"]
        Span["Span"]
    end

    AgentReply -- "on_reply" --> TracingMiddleware
    ModelInteraction -- "on_model_call" --> TracingMiddleware
    ToolExecution -- "on_acting" --> TracingMiddleware
    TracingMiddleware -- "calls" --> GetTracer
    TracingMiddleware -- "calls" --> GetAttrs
    GetAttrs -- "calls" --> ConvertPart
    TracingMiddleware -- "interacts" --> TracerProvider
    TracerProvider -- "yields" --> Span
```
Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132]`, `[src/agentscope/middleware/_tracing/_setup.py:11-19]`, `[src/agentscope/middleware/_tracing/_extractor.py:170-190]`, `[src/agentscope/middleware/_tracing/_converter.py:63-121]`

## OpenTelemetry 集成

OpenTelemetry 集成标准化了智能体运行、模型调用和工具执行被序列化为遥测数据的方式。它将内部配置值和提供方端点（例如 DashScope、OpenAI、Anthropic 和 Volcengine）映射到 `SpanAttributes` 中定义的标准 GenAI span 属性 [src/agentscope/middleware/_tracing/_attributes.py:8-154]()。`_extractor.py` 模块包含了从模型实例推导提供方名称的逻辑，其中对基于 `base_url` 的 OpenAI 兼容 API 有特殊处理 [src/agentscope/middleware/_tracing/_extractor.py:70-105]()。

关于链路追踪初始化（`_setup.py`）、OTLP 配置、后端集成、span 属性映射（`_converter.py`）、语义约定（`_attributes.py`）以及上下文传播（`_extractor.py`）的详细信息，请参阅 [OpenTelemetry 集成](#7.1)。

Sources: `[src/agentscope/middleware/_tracing/_setup.py:11-19]`, `[src/agentscope/middleware/_tracing/_extractor.py:69-105]`, `[src/agentscope/middleware/_tracing/_attributes.py:8-154]`

## 追踪中间件与装饰器

追踪通过 `TracingMiddleware` 注入执行流水线 [src/agentscope/middleware/_tracing/_trace.py:117-132]()，它挂接到 `on_reply`、`on_model_call` 和 `on_acting` 等关键生命周期事件。它负责流式响应的异步生成器包装 [src/agentscope/middleware/_tracing/_trace.py:86-110]()、错误记录，以及跨异步边界的状态码传播。该中间件还会为外部执行的工具或需要人机协同（HITL）确认的工具创建合成的 `execute_tool` span [src/agentscope/middleware/_tracing/_trace.py:173-198]()。

关于 `_trace.py` 中间件机制、辅助工具以及自定义组件埋点的详细信息，请参阅 [追踪中间件与装饰器](#7.2)。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132]`, `[src/agentscope/middleware/_tracing/_utils.py:60-79]`, `[src/agentscope/middleware/_tracing/_trace.py:86-110]`, `[src/agentscope/middleware/_tracing/_trace.py:173-198]`

## 代码实体映射

下表概括了高层可观测性概念与底层代码库实体之间的映射关系。

Title: "可观测性映射（自然语言空间到代码空间）"
```mermaid
graph LR
    subgraph "Natural_Language_Space"
        AgentReply["AgentReply"]
        ModelCall["ModelCall"]
        ToolExecution["ToolExecution"]
        ContextConversion["ContextConversion"]
        ProviderIdentification["ProviderIdentification"]
    end

    subgraph "Code_Entity_Space"
        OnReply["TracingMiddleware.on_reply:_trace.py"]
        OnModelCall["TracingMiddleware.on_model_call:_trace.py"]
        OnActing["TracingMiddleware.on_acting:_trace.py"]
        ConvertBlock["_convert_block_to_part:_converter.py"]
        GetProviderName["_get_provider_name:_extractor.py"]
    end

    AgentReply --- OnReply
    ModelCall --- OnModelCall
    ToolExecution --- OnActing
    ContextConversion --- ConvertBlock
    ProviderIdentification --- GetProviderName
```
Sources: `[src/agentscope/middleware/_tracing/_trace.py:137-142]`, `[src/agentscope/middleware/_tracing/_converter.py:63-121]`, `[src/agentscope/middleware/_tracing/_extractor.py:70-105]`

## 子页面

*   **[OpenTelemetry 集成](#7.1)** —— 介绍链路追踪初始化（`_setup.py`）、OTLP 配置、支持的后端、`_converter.py` 的 span 属性映射、`_attributes.py` 的语义约定，以及 `_extractor.py` 的上下文传播。详细信息请参阅 [OpenTelemetry 集成](#7.1)。
*   **[追踪中间件与装饰器](#7.2)** —— 讲解 `_trace.py` 中间件、辅助工具、链路追踪如何挂接到中间件挂载点，以及如何为自定义组件埋点。详细信息请参阅 [追踪中间件与装饰器](#7.2)。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132]`, `[src/agentscope/middleware/_tracing/_setup.py:11-19]`

---
