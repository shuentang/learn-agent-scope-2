# 多模态内容处理

## 目的与范围

本文详细介绍 AgentScope 2.0 中的多模态内容处理。框架在 Gemini、Anthropic、Ollama、DashScope、OpenAI、Moonshot、Volcengine 和 xAI 等多种模型提供商上支持富媒体输入和输出，包括图像、音频、视频和 PDF 文档。范围涵盖基于块的消息协议（`DataBlock`、`URLSource`、`Base64Source`）、媒体检索与 base64 编码逻辑、面向全模态（omni）音频模型的流式 WAV 头部、各提供商特定的格式化实现，以及工具结果提升（`promote_tool_result_images` 与待处理媒体处理）。

Sources: [src/agentscope/message/_block.py:1-126](), [src/agentscope/formatter/_openai_formatter.py:26-198](), [src/agentscope/formatter/_dashscope_formatter.py:26-196](), [src/agentscope/formatter/_moonshot_formatter.py:24-81]()

---

## 内容块与源架构

AgentScope 通过嵌入在 `Msg` 对象中的 `DataBlock` 实例来表示消息中的多模态数据 [src/agentscope/message/_block.py:83-92]()。`DataBlock` 将实际载荷管理委托给源抽象：`URLSource` 用于 URI 或本地文件路径，`Base64Source` 用于内存中的原始编码字符串 [src/agentscope/message/_block.py:56-75]()。

### 多模态内容实体映射

下图将概念层面的多模态领域映射到代码库中具体的 Python 类和模块。

标题："多模态内容实体映射"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        UserImage["UserUploadedImage"]
        LocalFile["LocalFilePath"]
        RemoteAudio["RemoteAudioStream"]
    end

    subgraph "CodeEntitySpace"
        Msg["Msg"]
        DataBlock["DataBlock"]
        URLSource["URLSource"]
        Base64Source["Base64Source"]
    end

    UserImage -->|encoded into| Base64Source
    LocalFile -->|referenced by| URLSource
    RemoteAudio -->|referenced by| URLSource

    Msg -->|contains blocks| DataBlock
    DataBlock -->|wraps source| URLSource
    DataBlock -->|wraps source| Base64Source
```

Sources: [src/agentscope/message/_block.py:56-92]()

| 类 | 用途 | 关键属性 |
| :--- | :--- | :--- |
| `DataBlock` | 表示单条媒体（图像、音频、视频、PDF）。 | `source`、`type="data"`、`name` [src/agentscope/message/_block.py:83-94]() |
| `URLSource` | 通过 URI（Web URL 或本地路径）引用媒体。 | `url`（遵循 RFC 3986）、`media_type` [src/agentscope/message/_block.py:67-75]() |
| `Base64Source` | 在内存中包含原始媒体数据。 | `data`（base64 字符串）、`media_type` [src/agentscope/message/_block.py:56-64]() |

Sources: [src/agentscope/message/_block.py:56-94]()

---

## 媒体检索、Base64 编码与流式 WAV 头部

模型提供商经常要求媒体载荷以 base64 编码字符串或特定 data URI 格式传输。AgentScope 的格式化器层自动完成检索和转换。

### 检索逻辑与提供商编码规则
1. **本地文件**：如果 `URLSource` 指定的 URI 以 `file://` 开头，格式化器会去掉前缀，从本地文件系统读取文件字节，并将其编码为 base64 [src/agentscope/formatter/_gemini_formatter.py:86-90](), [src/agentscope/formatter/_openai_formatter.py:106-109](), [src/agentscope/formatter/_anthropic_formatter.py:190-194]()。
2. **远程 URL**：标准 `http(s)://` URL 要么直接透传（适用于 OpenAI 和 DashScope 等支持远程 HTTPS URL 的提供商）[src/agentscope/formatter/_openai_formatter.py:110-112](), [src/agentscope/formatter/_dashscope_formatter.py:132-133]()，要么通过 `requests.get()` 下载并转换为 base64 data URI（适用于 Gemini、Anthropic 和 Moonshot 等更严格的 API）[src/agentscope/formatter/_gemini_formatter.py:97-100](), [src/agentscope/formatter/_anthropic_formatter.py:196-199](), [src/agentscope/formatter/_moonshot_formatter.py:49-52]()。
3. **流式音频与 WAV 头部**：对于全模态音频模型（例如 `OpenAIChatModel` 和 `DashScopeChatModel` 中的），流式音频块会通过工具函数（`_build_streaming_wav_header`、`_build_wav_header`）处理，以即时构建有效的 WAV 头部 [src/agentscope/model/_openai_chat/_model.py:10-13](), [src/agentscope/_utils/_audio.py:1-100]()。

### 媒体检索实体映射

下图将外部媒体引用映射到内部的格式化器和请求生成代码实体。

标题："媒体检索实体映射"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        ExternalURL["RemoteHTTPSURL"]
        DiskFile["LocalDiskFile"]
    end

    subgraph "CodeEntitySpace"
        GeminiFormatter["_GeminiFormatterBase"]
        AnthropicFormatter["_AnthropicFormatterBase"]
        MoonshotFormatter["_moonshot_format_media_source"]
    end

    ExternalURL -->|requests.get + base64 encode| GeminiFormatter
    ExternalURL -->|requests.get + base64 encode| AnthropicFormatter
    ExternalURL -->|requests.get + base64 encode| MoonshotFormatter
    DiskFile -->|read bytes + base64 encode| GeminiFormatter
    DiskFile -->|read bytes + base64 encode| AnthropicFormatter
    DiskFile -->|read bytes + base64 encode| MoonshotFormatter
```

Sources: [src/agentscope/formatter/_gemini_formatter.py:71-108](), [src/agentscope/formatter/_anthropic_formatter.py:176-205](), [src/agentscope/formatter/_moonshot_formatter.py:27-54]()

### 媒体编码流水线

标题："模型调用中的媒体编码流程"
```mermaid
sequenceDiagram
    participant M as ChatModelBase
    participant F as FormatterBase
    participant S as _GeminiFormatterBase
    participant B as DataBlock

    M->>F: format(messages)
    loop For each message block
        F->>B: get_content_blocks()
        alt is DataBlock
            F->>S: _format_gemini_data_block(block)
            alt is Base64Source
                S-->>F: Return inline_data dict
            else is URLSource
                S->>S: Read file or requests.get(url)
                S->>S: base64.b64encode()
                S-->>F: Return inline_data dict
            end
        end
    end
    F-->>M: list[dict[str, Any]] formatted messages
```

Sources: [src/agentscope/formatter/_gemini_formatter.py:31-61]()

---

## 提供商特定的多模态格式化

不同模型后端对多模态内容需要不同的 JSON 载荷。AgentScope 将这种差异封装在各提供商特定的格式化器中。

### Gemini 格式化器（`_GeminiFormatterBase`）
- 将 `DataBlock` 格式化为 Gemini 的 `inline_data` 格式，其中包含 `data`（base64 字符串）和 `mime_type` [src/agentscope/formatter/_gemini_formatter.py:76-82]()。
- 支持 `image/*`、`audio/*`、`video/*` 和 `application/pdf` 媒体类型 [src/agentscope/formatter/_gemini_formatter.py:117-124]()。
- 通过读取本地文件处理 `file://` URL，通过下载并进行 base64 编码处理 `http(s)://` URL [src/agentscope/formatter/_gemini_formatter.py:86-100]()。

Sources: [src/agentscope/formatter/_gemini_formatter.py:31-124]()

### Anthropic 格式化器（`_AnthropicFormatterBase`）
- 将 `DataBlock` 格式化为 Anthropic 的 `image` 或 `source` 内容类型，包含 `media_type` 和 `data`（base64 字符串）[src/agentscope/formatter/_anthropic_formatter.py:176-182]()。
- 支持 `image/*`、`audio/*`、`video/*` 和 `application/pdf` 媒体类型 [src/agentscope/formatter/_anthropic_formatter.py:210-217]()。
- 下载远程 URL，并将本地文件转换为 base64 [src/agentscope/formatter/_anthropic_formatter.py:190-199]()。

Sources: [src/agentscope/formatter/_anthropic_formatter.py:158-217]()

### OpenAI 格式化器（`_OpenAIFormatterBase`）
- 将图像块映射为 `{"type": "image_url", "image_url": {"url": ...}}` [src/agentscope/formatter/_openai_formatter.py:117-120]()。
- 将音频块映射为 `{"type": "input_audio", "input_audio": {"data": ..., "format": ...}}`（支持 WAV 和 MP3）[src/agentscope/formatter/_openai_formatter.py:139-159]()。
- 将 PDF 文件映射为 OpenAI 文件内容部分 [src/agentscope/formatter/_openai_formatter.py:185-198]()。

Sources: [src/agentscope/formatter/_openai_formatter.py:30-198]()

### DashScope 格式化器（`_DashScopeFormatterBase`）
- 继承 OpenAI 兼容的多模态模式，并通过 `{"type": "video_url", "video_url": {"url": ...}}` 增加对视频数据块的显式支持 [src/agentscope/formatter/_dashscope_formatter.py:143-169]()。
- 在 `input_types` 中支持 `application/x-thinking`，以便在对话历史中回传 `reasoning_content` [src/agentscope/formatter/_dashscope_formatter.py:30-61]()。

Sources: [src/agentscope/formatter/_dashscope_formatter.py:63-169]()

### Moonshot 格式化器（`MoonshotChatFormatter`）
- 扩展 OpenAI 基础格式，但通过 `_moonshot_format_media_source()` 强制对远程图像 URL 进行本地下载和 base64 data URI 内联，因为 Moonshot 的视觉 API 拒绝原始 HTTPS URL [src/agentscope/formatter/_moonshot_formatter.py:24-56]()。
- 为思考模型（`kimi-k2.6`、`kimi-k2-thinking`）保留助手轮次中的 `reasoning_content` 字段 [src/agentscope/formatter/_moonshot_formatter.py:59-67]()。

Sources: [src/agentscope/formatter/_moonshot_formatter.py:24-81]()

### xAI 格式化器（`XAIChatFormatter`）
- 将 `DataBlock` 实例格式化为 `xai_sdk.chat.image` 对象，然后作为位置参数传给 `xai_sdk.chat.user()` [src/agentscope/formatter/_xai_formatter.py:58-97]()。
- `DataBlock` 仅支持 `image/jpeg` 和 `image/png` 媒体类型 [src/agentscope/formatter/_xai_formatter.py:113-116]()。
- 对图像内容下载远程 URL，并将本地文件转换为 base64 data URI [src/agentscope/formatter/_xai_formatter.py:76-97]()。

Sources: [src/agentscope/formatter/_xai_formatter.py:32-97](), [src/agentscope/formatter/_xai_formatter.py:113-116]()

---

## 工具结果与待处理媒体（`promote_tool_result_images`）

在多模态环境中执行的工具可能在 `ToolResultBlock` 中返回图像、图表或文件。由于许多 LLM API 强制执行严格的基于角色的内容限制（例如要求工具角色消息仅包含文本，或按特定顺序排列），格式化器实现了待处理媒体的累积与提升逻辑。

### 待处理媒体提升流程

标题："待处理媒体提升与工具结果处理"
```mermaid
graph TD
    ContentIteration["IterateMessageContentBlocks"] --> CheckBlock{BlockType}
    
    CheckBlock -->|DataBlock| AccumulateMedia["HoldMediaInPendingMediaList"]
    CheckBlock -->|ToolResultBlock| FlushPending["FlushPendingMediaIntoMessageSequence"]
    CheckBlock -->|TextBlock| AppendText["AppendTextToContentParts"]
    
    FlushPending --> OutputMessages["GenerateProviderCompatiblePayload"]
    AppendText --> OutputMessages
```

Sources: [src/agentscope/formatter/_moonshot_formatter.py:137-140](), [src/agentscope/formatter/_gemini_formatter.py:190-196](), [src/agentscope/formatter/_anthropic_formatter.py:60-72]()

- **待处理媒体缓冲区**：Moonshot、Gemini 和 Anthropic 的格式化器在块迭代期间维护一个 `pending_media` 累积器，在处理后续非工具块或工具消息之前刷新已提升的媒体元素 [src/agentscope/formatter/_moonshot_formatter.py:137-140](), [src/agentscope/formatter/_gemini_formatter.py:190-196](), [src/agentscope/formatter/_anthropic_formatter.py:60-72]()。
- **HintBlock 注入**：`HintBlock` 实例允许将多模态参考提示或用户反馈直接注入智能体推理上下文，格式化器会将其转换为适当的 `user` 角色轮次 [src/agentscope/message/_block.py:101-115](), [src/agentscope/formatter/_gemini_formatter.py:171-196](), [src/agentscope/formatter/_anthropic_formatter.py:124-157](), [src/agentscope/formatter/_moonshot_formatter.py:179-183](), [src/agentscope/formatter/_xai_formatter.py:167-181]()。

Sources: [src/agentscope/message/_block.py:101-115](), [src/agentscope/formatter/_moonshot_formatter.py:137-183](), [src/agentscope/formatter/_gemini_formatter.py:171-196](), [src/agentscope/formatter/_anthropic_formatter.py:60-157](), [src/agentscope/formatter/_xai_formatter.py:167-181]()

---
