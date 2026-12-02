# 文本转语音（TTS）模型

AgentScope 中的文本转语音（TTS）模块提供了一套统一、可直接用于生产环境的抽象，用于把智能体生成的文本转换为音频输出 [src/agentscope/tts/__init__.py:1-25]()。它既支持传统的非实时合成（批处理与流式输出），也支持通过 WebSocket 实现的低延迟实时流式输入合成 [src/agentscope/middleware/_tts_middleware.py:21-39]()。该系统通过 `TTSMiddleware` 直接集成到智能体推理循环中，将助手的文本块转换为流式音频数据块（`DataBlock`）[src/agentscope/middleware/_tts_middleware.py:21-118]()。

---

## 1. TTS 模型架构与基类（`TTSModelBase`）

抽象基类 `TTSModelBase` 为 AgentScope 中所有 TTS 提供方确立了标准接口、配置与生命周期管理 [src/agentscope/tts/_tts_base.py:18-31]()。

### 核心生命周期方法与模式
- **非实时模式（`realtime = False`）**：子类实现 `synthesize(text, **kwargs)`，它接收一个文本字符串并返回单个 `TTSResponse` 或一个 `AsyncGenerator[TTSResponse, None]` [src/agentscope/tts/_tts_base.py:187-191]()。`connect()`、`close()` 和 `push()` 都提供了默认的空操作实现，因此当这些钩子被调用时，非实时模型能够优雅降级 [tests/tts_dashscope_test.py:6-7]()、[tests/tts_dashscope_test.py:172-184]()。
- **实时模式（`realtime = True`）**：子类管理一个持久化的双向会话（例如 WebSocket 连接）。生命周期操作由异步上下文管理器（`__aenter__` 与 `__aexit__`）控制 [src/agentscope/tts/_tts_base.py:76-92]()：
  - `connect()`：建立与提供方服务的底层连接 [src/agentscope/tts/_tts_base.py:93-101]()。
  - `push(text)`：以非阻塞方式异步地将增量文本块推入当前活跃的合成队列 [src/agentscope/tts/_tts_base.py:112-138]()。
  - `synthesize()`：在实时模式下充当排空（drain）操作，阻塞直到所有已推入的 token 都被处理完毕、最终音频流完成 [src/agentscope/tts/_tts_base.py:187-198]()。
  - `close()`：清理资源并断开网络连接 [src/agentscope/tts/_tts_base.py:103-110]()。

`TTSResponse` 包装了结果 `DataBlock`（其中包含带有 `audio/wav` 等媒体类型的 `Base64Source`）、可选的 token/字符使用量统计（`TTSUsage`），以及一个 `is_last` 布尔标志 [src/agentscope/tts/__init__.py:4-6]()、[src/agentscope/tts/_dashscope/_realtime_model.py]()。

### 图：TTS 核心实体与数据流

标题："TTS 核心实体架构"
```mermaid
graph TD
    subgraph "Natural_Language_Space"
        A["Agent Text Output"] --> B["TTSMiddleware.on_reply()"]
    end

    subgraph "Code_Entity_Space"
        C["TTSModelBase"] --> |"manages lifecycle"| D["connect() / push() / synthesize() / close()"]
        C --> |"returns"| E["TTSResponse"]
        E --> |"contains"| F["DataBlock"]
        F --> |"wraps"| G["Base64Source"]
        E --> |"reports"| H["TTSUsage"]
    end

    B -.-> C
```

Sources: [src/agentscope/tts/__init__.py:4-6](), [src/agentscope/middleware/_tts_middleware.py:51-118](), [src/agentscope/tts/_tts_base.py:18-138](), [tests/tts_dashscope_test.py:6-7](), [tests/tts_dashscope_test.py:172-184]()

---

## 2. 提供方实现

AgentScope 内置了对 DashScope、Google Gemini 和 OpenAI 的集成 [src/agentscope/tts/__init__.py:7-13]()。

### DashScope 实现
- **`DashScopeTTSModel`**：使用 DashScope 服务的标准非实时及输出流式 TTS 模型 [src/agentscope/tts/__init__.py:9]()。当 `stream=False` 时，它会将 API 返回的各分块聚合为一个完整的 WAV 容器 [src/agentscope/tts/_dashscope/_model.py:146-180]()。
- **`DashScopeRealtimeTTSModel`**：通过底层实时端点，借助 WebSocket 实现实时流式输入合成 [src/agentscope/tts/__init__.py:10]()。它利用内部回调机制处理异步音频增量与线程同步事件 [src/agentscope/tts/_dashscope/_realtime_model.py]()。
- **`DashScopeCosyVoiceTTSModel`**：提供对 CosyVoice（`cosyvoice-v3-plus`、`cosyvoice-v3-flash`）等高级模型的访问，支持韵律控制、音色预设，以及通过 `_make_cosyvoice_callback_class()` 基于回调的音频累积 [src/agentscope/tts/__init__.py:8]()、[src/agentscope/tts/_dashscope/_cosyvoice_utils.py:41-45]()、[src/agentscope/tts/_dashscope/_cosyvoice_models/cosyvoice-v3-flash.yaml:1-23]()。

### Gemini 实现
- **`GeminiTTSModel`**：使用 Google GenAI 的 `generateContent` API 并采用音频响应模态 [src/agentscope/tts/__init__.py:12]()、[src/agentscope/tts/_gemini/_model.py]()。
- **PCM 封装**：由于 Gemini 返回的是原始 24kHz 单声道 16 位 PCM 字节，该模型会使用流式 WAV 头工具将其封装进自包含的 WAV 头中，使前端客户端能够直接播放生成的音频 [src/agentscope/tts/_gemini/_model.py]()。
- **流式输出**：支持基于生成器的响应结构，以逐块产出增量 `TTSResponse` [src/agentscope/tts/__init__.py:12]()。

### OpenAI 实现
- **`OpenAITTSModel`**：使用 OpenAI Audio Speech 端点实现文本转语音 [src/agentscope/tts/__init__.py:13]()、[src/agentscope/tts/_openai/_model.py:46-50]()。
- **格式与流式**：通过 `_media_types` 支持映射到相应 MIME 媒体类型的多种输出格式，并内置对单次聚合（`_aggregate`）与增量流式（`_stream`）两种方式的支持 [src/agentscope/tts/_openai/_model.py:24-31]()、[src/agentscope/tts/_openai/_model.py:177-205]()。

Sources: [src/agentscope/tts/__init__.py:7-13](), [src/agentscope/tts/_dashscope/_realtime_model.py](), [src/agentscope/tts/_dashscope/_cosyvoice_utils.py:41-45](), [src/agentscope/tts/_dashscope/_cosyvoice_models/cosyvoice-v3-flash.yaml:1-23](), [src/agentscope/tts/_openai/_model.py:24-50](), [src/agentscope/tts/_openai/_model.py:177-205](), [src/agentscope/tts/_gemini/_model.py](), [src/agentscope/tts/_dashscope/_model.py:146-180]()

---

## 3. 配置与发现（`TTSModelCard` 与凭据）

### 模型卡片与 YAML 发现
- **`TTSModelCard`**：封装 TTS 模型的元数据，包括模型名称、标签、支持的输入类型、输出类型以及可用音色列表 [src/agentscope/tts/__init__.py:5]()。
- **YAML 发现**：具体的 TTS 模型子类通过扫描提供方专属 `_models` 目录中的 YAML 配置文件（例如 `cosyvoice-v3-flash.yaml`）来实现发现 [src/agentscope/tts/_dashscope/_cosyvoice_models/cosyvoice-v3-flash.yaml:1-23]()、[src/agentscope/tts/_tts_base.py:140-184]()。

### 凭据映射
凭据继承自 `CredentialBase`，并通过 `get_tts_model_classes()` 声明对 TTS 的支持 [src/agentscope/credential/_dashscope.py:48-61]()。例如，`DashScopeCredential` 映射到 `DashScopeTTSModel`、`DashScopeRealtimeTTSModel` 和 `DashScopeCosyVoiceTTSModel` [src/agentscope/credential/_dashscope.py:48-61]()。

Sources: [src/agentscope/tts/__init__.py:5](), [src/agentscope/tts/_tts_base.py:140-184](), [src/agentscope/credential/_dashscope.py:48-61](), [src/agentscope/tts/_dashscope/_cosyvoice_models/cosyvoice-v3-flash.yaml:1-23]()

---

## 4. `TTSMiddleware` 与事件流

`TTSMiddleware` 拦截智能体的 `on_reply` 事件流，将文本生成转换为语音事件 [src/agentscope/middleware/_tts_middleware.py:21-58]()。

### 运行模式
1. **非实时路径（`realtime = False`）**：
   - 从传入的 `TextBlockDeltaEvent` 对象中累积文本 [src/agentscope/middleware/_tts_middleware.py:67-68]()。
   - 收到 `TextBlockEndEvent` 后，调用 `tts.synthesize(full_text)` 并发出 `DATA_BLOCK_START`、`DATA_BLOCK_DELTA` 和 `DATA_BLOCK_END` 事件 [src/agentscope/middleware/_tts_middleware.py:82-117]()。
2. **实时路径（`realtime = True`）**：
   - 对每个 `TextBlockDeltaEvent` 立即调用 `tts.push(delta)` [src/agentscope/middleware/_tts_middleware.py:69-70]()。
   - 收到 `TextBlockEndEvent` 后，调用 `tts.synthesize()` 刷新剩余的音频缓冲区，并发出相应的音频块事件 [src/agentscope/middleware/_tts_middleware.py:86-97]()。

### 图：中间件拦截与事件流

标题："TTSMiddleware 事件拦截流程"
```mermaid
sequenceDiagram
    participant Agent as "Agent.reply_stream()"
    participant Middleware as "TTSMiddleware.on_reply()"
    participant TTS as "TTSModelBase"
    participant Stream as "Event Stream Consumer"

    Agent->>Middleware: "TextBlockDeltaEvent(delta='Hello')"
    alt "realtime=True"
        Middleware->>TTS: "push('Hello')"
        TTS-->>Middleware: "TTSResponse(audio_chunk)"
        Middleware->>Stream: "DATA_BLOCK_START / DELTA"
    else "realtime=False"
        Note over Middleware: "Buffer text internally"
    end
    Middleware->>Stream: "TextBlockDeltaEvent('Hello')"

    Agent->>Middleware: "TextBlockEndEvent"
    alt "realtime=True"
        Middleware->>TTS: "synthesize() (drain)"
    else "realtime=False"
        Middleware->>TTS: "synthesize(full_text)"
    end
    TTS-->>Middleware: "TTSResponse(audio)"
    Middleware->>Stream: "DATA_BLOCK_START"
    Middleware->>Stream: "DATA_BLOCK_DELTA(audio)"
    Middleware->>Stream: "DATA_BLOCK_END"
    Middleware->>Stream: "TextBlockEndEvent"
```

Sources: [src/agentscope/middleware/_tts_middleware.py:21-174](), [tests/tts_middleware_test.py:49-124]()

---

## 5. 服务层与 `tts_model_router`

在服务应用层，TTS 模型通过 FastAPI 路由动态解析并暴露。

### 服务集成
- **模型解析**：诸如 `_resolve_tts_class` 的辅助函数会检查凭据类型与模型名称，以实例化正确的 `TTSModelBase` 子类 [tests/tts_dashscope_test.py:27-35]()。
- **`tts_model_router`**：暴露用于列出受支持 TTS 模型、查询已配置凭据下的音色目录，以及在多租户应用部署中执行音频合成校验的端点。

### 图：服务路由与解析

标题："TTS 服务路由与解析"
```mermaid
graph TD
    subgraph "Natural_Language_Space"
        A["Client API Request"] --> B["tts_model_router"]
    end

    subgraph "Code_Entity_Space"
        B --> C["_resolve_tts_class()"]
        C --> D["CredentialBase.get_tts_model_classes()"]
        D --> E["DashScopeCredential"]
        E --> F["DashScopeTTSModel"]
        F --> G["TTSModelBase"]
    end
```

Sources: [tests/tts_dashscope_test.py:27-35](), [src/agentscope/credential/_dashscope.py:48-61]()

---
