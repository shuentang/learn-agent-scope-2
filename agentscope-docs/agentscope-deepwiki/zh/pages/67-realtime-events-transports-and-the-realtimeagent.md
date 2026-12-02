# 实时事件、传输层与 RealtimeAgent

本 wiki 页面介绍 AgentScope 中的实时语音到语音子系统，重点包括事件类型定义（`ModelEvent`）、语音活动检测（VAD）与轮次检测机制、用于打断（barge-in）处理的截断支持、音频传输层抽象（`TransportBase` 与 `LocalAudioTransport`），以及将模型会话、状态和工具串联为双向语音循环的 `RealtimeAgent` 类 [src/agentscope/agent/_realtime/_agent.py:102-131]()，[tests/realtime_agent_test.py:29-40]()。

Sources: [src/agentscope/agent/_realtime/_agent.py:102-131](), [tests/realtime_agent_test.py:29-40]()

---

## 1. 实时模型事件（`ModelEvent`）

实时模型集成会从 WebSocket 连接流式传输异步事件。这些事件被解析为实时事件模块中定义的 `ModelEvent` 类型化子类 [src/agentscope/agent/_realtime/_agent.py:10-10]()，[tests/realtime_agent_test.py:59-59]()。关键事件类型包括：

*   `AudioDeltaEvent`：承载来自模型的增量 PCM 音频块（`pcm`）和采样率元数据 [tests/realtime_agent_test.py:103-103]()
*   `TranscriptDeltaEvent`：承载助手语音的增量文本转录片段 [tests/realtime_agent_test.py:102-102]()
*   `ResponseDoneEvent`：表示模型响应轮次完成，包含 token 用量计数 [tests/realtime_agent_test.py:111-111]()
*   `SpeechStartedEvent` / `SpeechEndedEvent`：表示用户或模型语音的 VAD 状态转换 [tests/realtime_agent_test.py:88-88]()
*   `InputTranscriptionEvent`：包含用户音频输入的转写文本 [tests/realtime_agent_test.py:89-89]()
*   `ResponseCreatedEvent`：表示模型已开始生成响应 [tests/realtime_agent_test.py:90-90]()
*   `SessionEndedEvent`：表示模型会话已结束 [tests/realtime_agent_test.py:188-193]()

这些事件在 `RealtimeAgent.reply_stream()` 异步生成器内被消费，用于更新内部跟踪状态，并向后续消费者发出相应的 `AgentEvent` 对象 [src/agentscope/agent/_realtime/_agent.py:102-131]()，[tests/realtime_agent_test.py:182-190]()。

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL_EV["ModelWebSocketStream"] --> NL_PARSE["EventParsingAndTranslation"]
    end

    subgraph "CodeEntitySpace"
        WS["RealtimeModelBase.events"] --> EV["ModelEventSubclasses"]
        EV --> ADE["AudioDeltaEvent"]
        EV --> TDE["TranscriptDeltaEvent"]
        EV --> RDE["ResponseDoneEvent"]
        EV --> RCE["ResponseCreatedEvent"]
        EV --> SEE["SessionEndedEvent"]
        EV --> STE["SpeechStartedEvent"]
        EV --> SEE2["SpeechEndedEvent"]
        EV --> ITE["InputTranscriptionEvent"]
        EV --> AGENT["RealtimeAgent.reply_stream"]
    end

    classDef default font-family:monospace;
    class WS,EV,ADE,TDE,RDE,RCE,SEE,STE,SEE2,ITE,AGENT default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:102-131](), [tests/realtime_agent_test.py:88-112]()

---

## 2. VAD 与轮次检测

语音活动检测（VAD）决定用户语音边界如何判定。AgentScope 既支持提供方原生的轮次检测，也支持通过 `VADBase` 由调用方管理的 VAD [src/agentscope/agent/_realtime/_agent.py:162-170]()，[tests/realtime_agent_test.py:39-40]()。

*   `VADBase` 与 `SpeechTransition`：当向 `RealtimeAgent` 提供自定义 VAD 引擎时，提供方侧的轮次检测将被禁用（`turn_detection_disabled=True`），以确保轮次边界只有一个事实来源 [src/agentscope/agent/_realtime/_agent.py:162-170]()，[tests/realtime_agent_test.py:171-174]()
*   **打断（barge-in）处理**：当用户抢话打断模型时，`STARTED` 语音转换会中止当前正在播放的助手回复 [src/agentscope/agent/_realtime/_agent.py:165-167]()
*   **轮次完成**：`ENDED` 语音转换会结束用户的音频轮次，提交缓冲区，并请求模型响应 [src/agentscope/agent/_realtime/_agent.py:167-170]()

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL_VAD["UserVoiceActivity"] --> NL_TRANS["SpeechStateTransitions"]
    end

    subgraph "CodeEntitySpace"
        AF["AudioFrame"] --> VAD["VADBase.on_audio_frame"]
        VAD --> ST["SpeechTransition"]
        ST -- "SpeechTransition.STARTED" --> CR["RealtimeAgent.cancel_response"]
        ST -- "SpeechTransition.ENDED" --> CT["RealtimeAgent.commit_turn"]
        CT --> RR["RealtimeAgent.request_response"]
    end

    classDef default font-family:monospace;
    class AF,VAD,ST,CR,CT,RR default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:162-170](), [tests/realtime_agent_test.py:39-40]()

---

## 3. 截断支持与中断管理

当用户打断正在进行的助手轮次（barge-in）时，系统必须协调实际播放给用户的音频与模型生成的音频之间的差异。这通过截断配置和 `_Reply` 对齐辅助类来管理 [src/agentscope/agent/_realtime/_agent.py:69-83]()，[tests/realtime_agent_test.py:30-34]()。

*   `_Reply`：跟踪进行中的助手响应项，维护音频时长（毫秒）与转录长度之间的对齐标记 [src/agentscope/agent/_realtime/_agent.py:69-83]()。
*   中断处理会计算与中断前已向用户播放的音频时长精确匹配的转录前缀 [src/agentscope/agent/_realtime/_agent.py:69-83]()。

```mermaid
graph TD
    UI["UserInterruptEvent"] --> CA["RealtimeAgent.clear_audio"]
    CA --> PP["PlayoutPosition"]
    PP --> SP["_Reply.spoken_prefix"]
    SP --> TR["RealtimeModelBase.truncate"]

    classDef default font-family:monospace;
    class UI,CA,PP,SP,TR default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:69-83](), [tests/realtime_agent_test.py:30-34]()

---

## 4. 传输层（`TransportBase` 与 `LocalAudioTransport`）

传输层将输入/输出通道（例如本地麦克风/扬声器，或浏览器 WebRTC/WebSocket 连接）与 `RealtimeAgent` 逻辑解耦 [src/agentscope/agent/_realtime/_agent.py:102-121]()，[tests/realtime_agent_test.py:38-38]()。

*   `TransportBase`：抽象基类，定义用于流式传输传入音频与控制帧的接口方法 [tests/realtime_agent_test.py:38-38]()。
*   `AudioFrame`：传入 PCM 音频块的数据容器 [tests/realtime_agent_test.py:30-30]()。
*   `ControlFrame`：承载控制指令（例如 UI 中断、用户键入轮次）[tests/realtime_agent_test.py:31-32]()。
*   `PlayoutPosition`：跟踪播放时间戳，以协调打断清理 [tests/realtime_agent_test.py:34-34]()。
*   `LocalAudioTransport`：实现声卡输入与输出循环，用于本地测试和终端运行 [tests/realtime_agent_test.py:3-3]()。

```mermaid
graph TD
    TB["TransportBase"] --> LAT["LocalAudioTransport"]
    LAT --> INC["incoming() -> AsyncIterator[TransportFrame]"]
    LAT --> SA["send_audio(pcm, item_id)"]
    LAT --> CA["clear_audio() -> PlayoutPosition"]

    classDef default font-family:monospace;
    class TB,LAT,INC,SA,CA default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:102-121](), [tests/realtime_agent_test.py:29-40]()

---

## 5. `RealtimeAgent` 与语音循环串联

`RealtimeAgent` 类通过将模型会话生命周期与各传输层连接解耦，来编排双向语音对话 [src/agentscope/agent/_realtime/_agent.py:102-121]()。

### 会话分离与生命周期
三种不同的生命周期被有意分开 [src/agentscope/agent/_realtime/_agent.py:102-121]()：
1.  **智能体与模型会话**：通过 `async with agent:` 打开，并在多个客户端连接和传输层重连期间保持活跃 [src/agentscope/agent/_realtime/_agent.py:102-121]()。模型会话可能在长时间静默期间超时，并在下一次说话时重新建立，而无需触碰传输层 [src/agentscope/agent/_realtime/_agent.py:102-121]()。
2.  **传输层连接**：由调用方拥有；可以断开并重连，而不会丢失模型会话状态 [src/agentscope/agent/_realtime/_agent.py:102-121]()。
3.  **`reply_stream()`**：为活跃的流式执行同时借用智能体会话和传输层 [src/agentscope/agent/_realtime/_agent.py:102-121]()。

### 工具包与状态集成
`RealtimeAgent` 接受可选的 `Toolkit` 和 `AgentState` [src/agentscope/agent/_realtime/_agent.py:133-181]()。当模型触发工具调用事件时，智能体在本地执行该工具，通过 `state.permission_context` 评估权限，并将得到的 `ToolResultBlock` 推送回模型 [src/agentscope/agent/_realtime/_agent.py:133-181]()，[tests/realtime_agent_test.py:205-208]()。

```mermaid
graph TD
    RA["RealtimeAgent"] --> MOD["RealtimeModelBase"]
    RA --> TK["Toolkit"]
    RA --> ST["AgentState"]
    RA --> TR["TransportBase"]
    RA --> RS["reply_stream"]
    RS --> EV["AgentEvent stream"]

    classDef default font-family:monospace;
    class RA,MOD,TK,ST,TR,RS,EV default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:102-181](), [tests/realtime_agent_test.py:205-208]()

---
