# RealtimeModelBase 与各提供方实现

## 目的与范围

本文档详细说明 AgentScope 2.0 中的实时语音模型架构（`src/agentscope/realtime/__init__.py`）[src/agentscope/realtime/__init__.py:1-7]()，其提供全双工语音到语音能力。内容涵盖由 `RealtimeModelBase` 管理的生命周期 [src/agentscope/realtime/_base.py:33-40]()、WebSocket 异步读取循环与经由 `_parse` 的协议转换、模型卡 YAML 模式、凭据集成（`get_realtime_model_classes`）[src/agentscope/credential/_xai.py:48-53]()，以及针对 OpenAI（`OpenAIRealtimeModel`）[src/agentscope/realtime/_openai/_model.py:20-30]()、xAI（`XAIRealtimeModel`）[src/agentscope/realtime/_xai/_model.py:18-31]()、Gemini（`GeminiRealtimeModel`）[src/agentscope/realtime/_gemini/_model.py:27-45]()、DashScope（`DashScopeRealtimeModel`）[src/agentscope/realtime/_dashscope/_model.py:31-38]() 和 DashScope Audio（`DashScopeAudioRealtimeModel`）[src/agentscope/realtime/_dashscope/_audio_model.py:16-22]() 的具体提供方实现。

Sources: `src/agentscope/realtime/__init__.py:1-7`, `src/agentscope/realtime/_base.py:33-40`, `src/agentscope/credential/_xai.py:48-53`, `src/agentscope/realtime/_openai/_model.py:20-30`, `src/agentscope/realtime/_xai/_model.py:18-31`, `src/agentscope/realtime/_gemini/_model.py:27-45`, `src/agentscope/realtime/_dashscope/_model.py:31-38`, `src/agentscope/realtime/_dashscope/_audio_model.py:16-22`

---

## 1. RealtimeModelBase 生命周期与抽象接口

`RealtimeModelBase` 是 AgentScope 中所有全双工实时模型的抽象基类 [src/agentscope/realtime/_base.py:33-39]()。它统一了连接状态、双向音频/文本流式传输、工具结果提交、轮次提交以及基于 WebSocket 的事件迭代。

### 核心生命周期方法与属性

*   `connect(instructions: str, tools: list[dict] | None = None, **kwargs)`：与提供方建立 WebSocket 连接，并发送初始指令、工具以及提供方特定的会话配置 [src/agentscope/realtime/_base.py:146-164]()。
*   `close()`：取消后台读取任务，并优雅地关闭底层 WebSocket 连接 [src/agentscope/realtime/_base.py:167-168]()。
*   `push_audio(pcm: bytes)`：将原始 PCM16 单声道音频缓冲区推入模型输入流 [src/agentscope/realtime/_base.py:180-182]()。
*   `push_text(text: str)`：发送一个文本用户轮次，并请求模型立即响应 [src/agentscope/realtime/_base.py:184-188]()。
*   `push_tool_result(block: ToolResultBlock)`：将函数执行输出回传给模型会话 [src/agentscope/realtime/_base.py:190-192]()。
*   `commit_turn()`：将当前输入音频缓冲区提交为一个完整的用户轮次（在禁用服务端 VAD 时使用）[src/agentscope/realtime/_base.py:194-196]()。
*   `events()`：一个异步生成器，从内部响应队列中产出统一的 `ModelEvent` 实例 [src/agentscope/realtime/_base.py:171-173]()。

### 截断支持（`TruncationSupport`）

实时适配器使用 `TruncationSupport` 枚举声明其截断能力 [src/agentscope/realtime/_base.py:21-31]()：
*   `TruncationSupport.NONE`：提供方不支持服务端中断校正（例如 `XAIRealtimeModel`）[src/agentscope/realtime/_base.py:25]()。
*   `TruncationSupport.EXPLICIT`：提供方接受显式的截断帧（例如 `OpenAIRealtimeModel`）[src/agentscope/realtime/_base.py:29]()。
*   `TruncationSupport.SERVER`：提供方自行校正；`truncate` 为空操作（例如 `GeminiRealtimeModel`）[src/agentscope/realtime/_base.py:26]()。

Sources: `src/agentscope/realtime/_base.py:1-232`, `src/agentscope/realtime/_base.py:21-31`, `src/agentscope/realtime/_base.py:33-40`, `src/agentscope/realtime/_base.py:146-196`

---

## 2. WebSocket 读取循环与事件转换（`_parse`）

实时模型实现在连接后运行一个持久的后台读取任务（`_reader`）[src/agentscope/realtime/_openai/_model.py:136]()。该任务消费原始 WebSocket 帧，解码 JSON 载荷，并通过内部解析例程将其规范化为统一的 `ModelEvent` 子类。

每个具体的 `RealtimeModelBase` 实现中的 `_read()` 方法负责持续从 WebSocket 接收消息，并将解析后的 `ModelEvent` 对象放入 `asyncio.Queue` [src/agentscope/realtime/_openai/_model.py:136-137]()。随后 `events()` 方法从队列中产出这些事件 [src/agentscope/realtime/_openai/_model.py:149-155]()。`_parse()` 方法（或 `_read()` 中的类似逻辑）对于将提供方特定的 WebSocket 消息转换为标准化的 `agentscope.realtime._events.ModelEvent` 类型至关重要。

### 图：实时 WebSocket 传输与事件规范化

```mermaid
graph TD
    subgraph "Natural Language Space"
        NL_Agent["Real-time Voice Session & Agent"]
    end

    subgraph "Code Entity Space"
        RA["RealtimeAgent"]
        RM["RealtimeModelBase"]
        RM_Impl["OpenAIRealtimeModel / DashScopeRealtimeModel"]
        WS["websockets.connect (_ws)"]
        RT["asyncio.create_task (_reader)"]
        EQ["asyncio.Queue (_queue)"]
        ME["agentscope.realtime._events.ModelEvent"]

        RM -- "Inherits" --> RM_Impl
        RM_Impl -- "Manages" --> WS
        RM_Impl -- "Spawns" --> RT
        RT -- "Reads Frames" --> WS
        RT -- "Calls _parse()" --> EQ
        EQ -- "events()" --> RA
        EQ -- "Contains" --> ME
    end

    NL_Agent --> RA
```
Sources: `src/agentscope/realtime/_xai/_model.py:84-136`, `src/agentscope/realtime/_openai/_model.py:92-155`, `src/agentscope/realtime/_events.py:1-75`

---

## 3. 模型卡与凭据集成

实时模型依赖基于 YAML 的模型卡（`RealtimeModelCard`）与凭据子类来定义能力约束、采样率、token 上限和工厂映射。

### 模型卡 YAML 模式

每个实时模型都有一个关联的 YAML 卡片来定义其规格 [src/agentscope/realtime/_dashscope/_models/qwen3.8-omni-flash-realtime.yaml:1-26]()（`RealtimeModelCard`）：
```yaml
type: realtime_model
name: qwen3.8-omni-flash-realtime
label: Qwen3.8-Omni-Flash Realtime
status: active

input_types:
  - audio/pcm
  - image/jpeg
output_types:
  - audio/pcm
  - text/plain

input_sample_rate: 16000
output_sample_rate: 24000

supports_tools: true

max_context_tokens: 196608
max_audio_turns: 100
max_audio_duration_s: 600
max_session_duration_s: 7200
```
`RealtimeModelBase._find_card` 方法负责根据模型名称定位相应的 `RealtimeModelCard` [src/agentscope/realtime/_base.py:90-99]()。`list_models` 类方法则发现给定适配器所支持的全部模型卡 [src/agentscope/realtime/_base.py:101-125]()。

### 凭据注册

凭据充当工厂，通过 `get_realtime_model_classes()` 将提供方配置与具体的 `RealtimeModelBase` 实现关联起来 [src/agentscope/credential/_xai.py:48-53]()。

### 图：凭据与模型卡解析

```mermaid
graph TD
    subgraph "Natural Language Space"
        N1["API Keys & Provider Selection"]
    end
    subgraph "Code Entity Space"
        C1["CredentialBase"]
        C_OpenAI["OpenAICredential"]
        C_XAI["XAICredential"]
        C_Gemini["GeminiCredential"]
        C_DashScope["DashScopeCredential"]

        C1 -- "Inherits" --> C_OpenAI
        C1 -- "Inherits" --> C_XAI
        C1 -- "Inherits" --> C_Gemini
        C1 -- "Inherits" --> C_DashScope

        C_OpenAI -- "get_realtime_model_classes()" --> M_OpenAI["OpenAIRealtimeModel"]
        C_XAI -- "get_realtime_model_classes()" --> M_XAI["XAIRealtimeModel"]
        C_Gemini -- "get_realtime_model_classes()" --> M_Gemini["GeminiRealtimeModel"]
        C_DashScope -- "get_realtime_model_classes()" --> M_DashScope["DashScopeRealtimeModel"]
        C_DashScope -- "get_realtime_model_classes()" --> M_DashScopeAudio["DashScopeAudioRealtimeModel"]

        RC["RealtimeModelCard"]
        RC -- "Defines properties for" --> M_OpenAI
        RC -- "Defines properties for" --> M_XAI
        RC -- "Defines properties for" --> M_Gemini
        RC -- "Defines properties for" --> M_DashScope
        RC -- "Defines properties for" --> M_DashScopeAudio
    end

    N1 --> C_OpenAI
    N1 --> C_XAI
    N1 --> C_Gemini
    N1 --> C_DashScope
```
Sources: `src/agentscope/realtime/_model_card.py:1-50`, `src/agentscope/credential/_xai.py:48-53`, `src/agentscope/realtime/_dashscope/_models/qwen3.8-omni-flash-realtime.yaml:1-26`, `src/agentscope/realtime/_base.py:90-125`

---

## 4. 提供方实现

### 4.1 OpenAI 实时模型（`OpenAIRealtimeModel`）

`OpenAIRealtimeModel` 通过 OpenAI Realtime WebSocket 协议（`/v1/realtime`）通信 [src/agentscope/realtime/_openai/_model.py:20-30]()。
*   **参数**：可通过 `OpenAIRealtimeModel.Parameters` 配置，包括 `voice`（`alloy`、`marin` 等）、`turn_detection`（`server_vad`、`semantic_vad`、`none`）、VAD 阈值以及 `input_audio_transcription` 模型 [src/agentscope/realtime/_openai/_model.py:28-62]()。
*   **音频格式**：PCM 24 kHz 单声道输入与输出 [src/agentscope/realtime/_openai/_model.py:21-26]()。
*   **截断**：支持显式中断管理（`TruncationSupport.EXPLICIT`）[src/agentscope/realtime/_base.py:29]()。
*   **连接**：建立 WebSocket 连接，并发送包含指令与工具定义的 `session.update` 消息 [src/agentscope/realtime/_openai/_model.py:102-137]()。

Sources: `src/agentscope/realtime/_openai/_model.py:20-191`, `tests/realtime_openai_test.py:23-180`

### 4.2 xAI 实时模型（`XAIRealtimeModel`）

`XAIRealtimeModel` 通过 WebSocket（`/v1/realtime`）实现 Grok 语音到语音 API [src/agentscope/realtime/_xai/_model.py:18-31]()。
*   **参数**：包括 `voice`（例如 `"eve"`）、`turn_detection`、`vad_threshold`、`reasoning_effort` 和 `language_hint` [src/agentscope/realtime/_xai/_model.py:29-54]()。
*   **协议差异**：使用嵌套的 `session.audio` 块、正式可用（GA）的响应侧帧（`response.output_audio.delta`），以及以 `response_id` 为键的响应聚合 [src/agentscope/realtime/_xai/_model.py:20-27]()。
*   **截断**：声明 `TruncationSupport.NONE` [src/agentscope/realtime/_base.py:25]()。
*   **连接**：连接到 `wss://{credential.api_host}/v1/realtime` 并发送会话更新消息 [src/agentscope/realtime/_xai/_model.py:114-122]()。

Sources: `src/agentscope/realtime/_xai/_model.py:18-188`

### 4.3 Gemini 实时模型（`GeminiRealtimeModel`）

`GeminiRealtimeModel` 通过 WebSocket（`BidiGenerateContent`）集成 Google 的 Gemini Live 双向音频协议 [src/agentscope/realtime/_gemini/_model.py:27-45]()。
*   **音频格式**：输入采样率 16 kHz，输出采样率 24 kHz [tests/realtime_gemini_test.py:108-116]()。
*   **初始化配置**：发送 `setup` 载荷，其中包含生成配置、预置语音配置（例如 `"Puck"` 或 `"Kore"`）、自动活动检测参数以及工具声明 [tests/realtime_gemini_test.py:121-173]()。
*   **截断**：声明 `TruncationSupport.SERVER` [src/agentscope/realtime/_base.py:26]()。
*   **连接**：连接到 `wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent` 并发送 `setup` 消息 [src/agentscope/realtime/_gemini/_model.py:136-147]()。在接受后续输入之前，它会等待服务端确认 [src/agentscope/realtime/_gemini/_model.py:148-150]()。

Sources: `src/agentscope/realtime/_gemini/_model.py:1-489`, `tests/realtime_gemini_test.py:1-191`

### 4.4 DashScope 实时模型（`DashScopeRealtimeModel` 与 `DashScopeAudioRealtimeModel`）

`DashScopeRealtimeModel` 与 `DashScopeAudioRealtimeModel` 通过 WebSocket（`/api-ws/v1/realtime`）提供与阿里巴巴 Qwen-Omni 及 Qwen-Audio 实时语音 API 的集成 [src/agentscope/realtime/_dashscope/_model.py:31-38]()，[src/agentscope/realtime/_dashscope/_audio_model.py:16-22]()。
*   **参数**：可通过 `Parameters` 配置，包括 `voice`（例如 `"Cherry"` 或 `"longanqian"`）、`turn_detection`、VAD 阈值以及 `input_audio_transcription` [src/agentscope/realtime/_dashscope/_model.py:40-55]()，[src/agentscope/realtime/_dashscope/_audio_model.py:24-41]()。
*   **能力**：全双工 WebSocket 通信，支持 16 kHz 音频输入、24 kHz 输出、工具调用以及会话配置更新（`session.update`）[src/agentscope/realtime/_dashscope/_model.py:136-146]()。
*   **文本输入**：`DashScopeRealtimeModel` 支持音频/图像输入，而 `DashScopeAudioRealtimeModel` 支持文本输入（`supports_text_input = True`）[src/agentscope/realtime/_dashscope/_audio_model.py:43]() 和历史重放（`replay_history`）[src/agentscope/realtime/_dashscope/_audio_model.py:44]()。
*   **连接**：连接到由 `credential.base_url` 推导出的 DashScope 实时 WebSocket 端点，并发送会话初始化数据 [src/agentscope/realtime/_dashscope/_model.py:22-28]()，[src/agentscope/realtime/_dashscope/_model.py:121-136]()。

Sources: `src/agentscope/realtime/_dashscope/_model.py:1-445`, `src/agentscope/realtime/_dashscope/_audio_model.py:1-251`, `tests/realtime_dashscope_test.py:1-206`

---
