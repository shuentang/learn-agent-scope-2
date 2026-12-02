# 实时语音智能体

本页概述 AgentScope 中的实时语音到语音子系统，涵盖 `src/agentscope/realtime` 与 `src/agentscope/agent/_realtime` [src/agentscope/realtime/__init__.py:1-7]()。该架构支持全双工语音会话、统一事件流、音频传输层适配器以及 `RealtimeAgent` 协调循环 [src/agentscope/realtime/__init__.py:2-6]()。

Title: "Realtime Voice Subsystem Architecture"
```mermaid
graph TD
    subgraph "Natural_Language_Space"
        A["Full-Duplex Voice Session"] --> B["Unified Model Events"]
        A --> C["Audio Transport & VAD"]
    end
    subgraph "Code_Entity_Space"
        D["RealtimeAgent"] --> E["RealtimeModelBase"]
        D --> F["TransportBase"]
        E --> G["OpenAIRealtimeModel, XAIRealtimeModel, GeminiRealtimeModel, DashScopeRealtimeModel"]
        F --> H["LocalAudioTransport"]
    end
```
Sources: `src/agentscope/realtime/__init__.py`, `src/agentscope/realtime/_base.py`

---

## 11.1 RealtimeModelBase 与各提供方实现

`RealtimeModelBase` 定义了基于 WebSocket 的双向语音到语音流式模型的核心抽象约定 [src/agentscope/realtime/_base.py:20-26]()。它负责处理连接生命周期（`connect`/`close`）[src/agentscope/realtime/_base.py:151-174]()、带协议特定转换的 WebSocket 读取循环（`events`）[src/agentscope/realtime/_base.py:176-179]()，以及通过模型卡（`RealtimeModelCard`）进行的模型配置 [src/agentscope/realtime/_base.py:46-70]()。

具体实现包括 `OpenAIRealtimeModel`、`XAIRealtimeModel`、`GeminiRealtimeModel` 和 `DashScopeRealtimeModel` [src/agentscope/realtime/__init__.py:44-50]()，它们各自映射模型卡配置与提供方特定参数。这些模型管理各自的 WebSocket 连接，并将传入的 JSON 消息转换为统一的 `ModelEvent` 流 [src/agentscope/realtime/__init__.py:63-75]()。模型卡（例如 `qwen3.5-omni-flash-realtime.yaml` [src/agentscope/realtime/_dashscope/_models/qwen3.5-omni-flash-realtime.yaml:1]()）定义了诸如 `supports_tools` 和 `input_sample_rate` 等模型能力 [src/agentscope/realtime/_dashscope/_models/qwen3.5-omni-flash-realtime.yaml:1]()。

有关详细信息，请参阅 [RealtimeModelBase 与各提供方实现](#11.1)。

Sources: `src/agentscope/realtime/__init__.py`, `src/agentscope/realtime/_base.py`, `src/agentscope/realtime/_dashscope/_models/qwen3.5-omni-flash-realtime.yaml`

---

## 11.2 实时事件、传输层与 RealtimeAgent

实时子系统将传入的协议事件规范化为统一的 `ModelEvent` 子类（例如 `AudioDeltaEvent`、`TranscriptDeltaEvent`、`ToolCallEvent`、`ResponseDoneEvent` 和 `SpeechStartedEvent`）[src/agentscope/realtime/__init__.py:13-26]()。语音活动检测（`VADBase`）[src/agentscope/realtime/__init__.py:39]() 与音频传输层（`TransportBase`、`LocalAudioTransport`）[src/agentscope/realtime/__init__.py:31-38]() 负责管理音频流与端点检测。

`RealtimeAgent` [src/agentscope/agent/_realtime/_agent.py:102-131]() 将这些组件整合在一起，为模型会话、传输层连接以及 `reply_stream()` 执行期间临时借用的流分别管理生命周期，同时串联状态与工具执行。`RealtimeAgent` 构造函数接收一个 `RealtimeModelBase`、一个 `TransportBase`，以及可选的 `VADBase` 与 `TurnAggregator` [src/agentscope/agent/_realtime/_agent.py:133-184]()。它处理来自传输层的 `AudioFrame` 与 `ControlFrame` [src/agentscope/realtime/_transport/_base.py:1] FileResource，并发出 `AgentEvent` 实例 [src/agentscope/agent/_realtime/_agent.py:24-45]()。

Title: "Realtime Agent Event Flow"
```mermaid
graph TD
    subgraph "Natural_Language_Space"
        UI1["User Voice Audio"] --> UI2["AudioFrame Input"]
        UI3["Text Command"] --> UI4["ControlFrame TEXT"]
    end

    subgraph "Code_Entity_Space"
        UI2 --> VAD["VADBase"]
        VAD --> MA["RealtimeModelBase.push_audio"]
        UI4 --> MB["RealtimeModelBase.push_text"]
        MA --> EV["RealtimeModelBase.events"]
        MB --> EV
        EV --> TA["TurnAggregator"]
        TA --> AE["AgentEvent Stream"]
        AE --> RS["RealtimeAgent.reply_stream"]
        RS --> TR["TransportBase.send_audio"]
    end
```
Sources: `src/agentscope/realtime/__init__.py`, `src/agentscope/realtime/_base.py`, `src/agentscope/agent/_realtime/_agent.py`, `src/agentscope/realtime/_transport/_base.py`

有关详细信息，请参阅 [实时事件、传输层与 RealtimeAgent](#11.2)。

Sources: `src/agentscope/realtime/__init__.py`, `src/agentscope/realtime/_base.py`

---
