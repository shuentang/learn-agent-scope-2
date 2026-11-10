# 语音识别（ASR）模型

本页旨在记录 `agentscope.asr` 包，它在 AgentScope 中为自动语音识别（ASR）模型提供了统一的抽象框架。内容涵盖批处理转写工作流、实时流式音频输入能力、基础接口、响应容器、模型卡片元数据加载器，以及具体集成，例如 OpenAI 的转写模型（`gpt-4o-transcribe` 和 `gpt-4o-mini-transcribe`）。

---

## 1. 核心抽象

ASR 子系统围绕三个核心组件展开：定义执行契约的 `ASRModelBase` [src/agentscope/asr/_asr_base.py:19-30]()；封装转写结果的 `ASRResponse` [src/agentscope/asr/_asr_response.py:13-35]()；以及负责从 YAML 配置文件解析元数据与能力的 `ASRModelCard` [src/agentscope/asr/_asr_model_card.py:10-63]()。

### ASRModelBase 接口

`ASRModelBase` 是所有语音识别模型的抽象基类 [src/agentscope/asr/_asr_base.py:19-30]()。它负责异步上下文管理，并为具体实现声明抽象钩子。

*   **初始化**：配置底层模型名称、凭据以及提供方专属参数 [src/agentscope/asr/_asr_base.py:51-71]()。
*   **异步上下文管理器**：`__aenter__` 与 `__aexit__` 方法通过进入时自动调用 `connect()`、退出时自动调用 `close()`（即使发生异常时也会调用）来管理实时模型的连接 [src/agentscope/asr/_asr_base.py:72-109]()。批处理模型会跳过这些生命周期钩子。
*   **发现**：`list_models()` 会扫描实现目录中的 `.yaml` 文件，实例化 `ASRModelCard` 对象，并按实时能力对其进行过滤 [src/agentscope/asr/_asr_base.py:160-198]()。

```mermaid
graph TD
    ASRModelBase["ASRModelBase"] --> OpenAIASRModel["OpenAIASRModel"]
    ASRModelBase --> CustomRealtimeASRModel["CustomRealtimeASRModel"]
    
    subgraph "Lifecycle_And_Methods"
        aenter["__aenter__()"] --> connect["connect()"]
        push["push(audio)"] --> resp["ASRResponse"]
        transcribe["transcribe()"] --> resp
        aexit["__aexit__()"] --> close["close()"]
    end

    classDef default fill:#fff,stroke:#333,stroke-width:2px;
```
Sources: [src/agentscope/asr/_asr_base.py:19-198]()

### 响应与模型卡片

*   `ASRResponse`：一种数据结构，包装转写后的文本块（`TextBlock`）、唯一标识符、时间戳、响应类型（`asr`）、元数据以及完成标志（`is_last`）[src/agentscope/asr/_asr_response.py:13-35]()。
*   `ASRModelCard`：一个 Pydantic 模型，解析 YAML 文件以暴露元数据，例如模型名称、标签、输入媒体类型（`input_types`）、输出类型（`output_types`）、实时支持标志以及提供方专属的参数模式 [src/agentscope/asr/_asr_model_card.py:10-63]()。

```mermaid
graph TD
    subgraph "Natural_Language_To_Code_Entity_Space"
        NL_YAML["ASR_Model_Configuration_YAML"] -->|Parsed by| Code_Card["ASRModelCard.from_yaml()"]
        NL_Audio["Raw_Audio_Stream_Bytes"] -->|Processed by| Code_Model["ASRModelBase.transcribe()"]
        NL_Transcript["Transcribed_Text_Result"] -->|Wrapped in| Code_Resp["ASRResponse"]
    end

    classDef default fill:#fff,stroke:#333,stroke-width:2px;
```
Sources: [src/agentscope/asr/_asr_model_card.py:48-63](), [src/agentscope/asr/_asr_base.py:51-133](), [src/agentscope/asr/_asr_response.py:13-35]()

---

## 2. OpenAI ASR 实现

OpenAI 集成通过 `OpenAIASRModel` 实现，它把 AgentScope 的 ASR 接口桥接到 OpenAI 的 Audio Transcriptions API [src/agentscope/asr/_openai/_model.py:14-72]()。

### OpenAIASRModel 架构

*   **参数**：通过 `OpenAIASRModel.Parameters` 定义配置选项，接受可选的 ISO-639-1 语言代码以及提示词引导 [src/agentscope/asr/_openai/_model.py:17-28]()。
*   **客户端初始化**：实例化一个 `openai.AsyncClient`，使用从 `OpenAICredential` 中取得的 API 密钥、组织 ID 和自定义 base URL [src/agentscope/asr/_openai/_model.py:35-50]()。
*   **转写工作流**：`transcribe()` 方法校验输入缓冲区与文件名，编译提供方选项，并查询 `client.audio.transcriptions.create()`，返回一个包含 `TextBlock` 的 `ASRResponse` [src/agentscope/asr/_openai/_model.py:51-72]()。

```mermaid
sequenceDiagram
    participant User as Agent / Caller
    participant Model as OpenAIASRModel
    participant API as openai.AsyncClient

    User->>Model: transcribe(audio, filename, **kwargs)
    Model->>Model: Validate audio and filename are not empty
    Model->>Model: Compile parameters & user options
    Model->>API: client.audio.transcriptions.create(file, model, response_format)
    API-->>Model: TranscriptionResult (text)
    Model-->>User: ASRResponse(content=TextBlock(text))
```
Sources: [src/agentscope/asr/_openai/_model.py:51-72]()

### 模型卡片 YAML 定义

OpenAI 转写模型由存储在提供方模型注册目录下的配置文件定义：
*   `gpt-4o-transcribe.yaml`：声明支持标准音频格式（`audio/flac`、`audio/mpeg`、`audio/mp4`、`audio/ogg`、`audio/wav`、`audio/webm`）[src/agentscope/asr/_openai/_models/gpt-4o-transcribe.yaml:1-9]()。
*   `gpt-4o-mini-transcribe.yaml`：轻量级对应版本，具有相同的媒体类型约束 [src/agentscope/asr/_openai/_models/gpt-4o-mini-transcribe.yaml:1-9]()。

Sources: [src/agentscope/asr/_openai/_models/gpt-4o-transcribe.yaml:1-9](), [src/agentscope/asr/_openai/_models/gpt-4o-mini-transcribe.yaml:1-9]()

---

## 3. 凭据集成

身份验证与实例化通过 `OpenAICredential` [src/agentscope/credential/_openai.py:17-90]() 及其基类 `CredentialBase` [src/agentscope/credential/_base.py:18-145]() 接入 AgentScope 的凭据框架。

*   `OpenAICredential.get_asr_model_classes()` 返回一个包含 `OpenAIASRModel` 的列表 [src/agentscope/credential/_openai.py:79-84]()。
*   `CredentialBase.list_asr_models()` 遍历已注册的 ASR 类，并聚合它们各自的 `ASRModelCard` 条目 [src/agentscope/credential/_base.py:80-86]()。

```mermaid
graph TD
    subgraph "Credential_To_ASR_Code_Mapping"
        Cred["OpenAICredential"] -->|get_asr_model_classes()| ModelClass["OpenAIASRModel"]
        ModelClass -->|list_models()| Card["ASRModelCard"]
        Card -->|from_yaml()| YAML["gpt-4o-transcribe.yaml"]
    end

    classDef default fill:#fff,stroke:#333,stroke-width:2px;
```
Sources: [src/agentscope/credential/_openai.py:79-84](), [src/agentscope/credential/_base.py:80-86](), [src/agentscope/asr/_asr_base.py:160-198]()

---
