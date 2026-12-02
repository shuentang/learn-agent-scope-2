# 嵌入模型

AgentScope 中的嵌入模块为生成文本与多模态数据的向量表示提供了统一的、可用于生产的接口。它抽象了多种模型提供方，处理自动批处理与重试，支持多模态输入（`str`、`DataBlock`、`TextBlock`），并实现了一个本地缓存层以优化性能并降低 API 执行成本 [src/agentscope/embedding/_embedding_base.py:20-31]()。这些模型构成了检索增强生成（RAG）与长期记忆子系统的底层向量转换层。

来源：[src/agentscope/embedding/_embedding_base.py:20-31]()

---

## 1. 架构与基础抽象

AgentScope 中所有嵌入实现都派生自同一个基类，从而保证跨提供方一致的开发者体验与错误处理。

### EmbeddingModelBase
`EmbeddingModelBase` 定义了所有嵌入模型的核心契约 [src/agentscope/embedding/_embedding_base.py:34-52]()。它通过 `InputT` 使用泛型输入类型，以处理文本（`str`、`TextBlock`）与多模态（`DataBlock`）内容 [src/agentscope/embedding/_embedding_base.py:20-31]()。
- **自动批处理**：`__call__` 方法根据 `batch_size` 将传入载荷切分为块，通过 `asyncio.gather` 并发分发，并合并结果向量 [src/agentscope/embedding/_embedding_base.py:34-52]()。
- **重试逻辑**：它为批量 API 调用包装了重试机制 [src/agentscope/embedding/_embedding_base.py:34-52]()。子类通过重写 `_get_retryable_exceptions` 来指定提供方特定的瞬时错误 [src/agentscope/embedding/_embedding_base.py:50-52]()。
- **参数与维度**：`dimensions` 被视为实例上的一等必需属性，而非可调参数 [src/agentscope/embedding/_embedding_base.py:54-84]()。子类扩展嵌套的 `Parameters` 类以支持非维度设置（例如 Gemini 的 `task_type`）[src/agentscope/embedding/_embedding_base.py:54-68]()。

来源：[src/agentscope/embedding/_embedding_base.py:20-164]()

### EmbeddingResponse 与用量
嵌入操作的输出被包装在 `EmbeddingResponse` 实例中 [src/agentscope/embedding/_embedding_response.py:7-14]()：
- `embeddings`：浮点向量列表 [src/agentscope/embedding/_embedding_response.py:7-14]()。
- `usage`：记录 token 数量与已用执行时间的 `EmbeddingUsage` 对象 [src/agentscope/embedding/_embedding_usage.py:11]()。
- `source`：指示响应来自 `"api"` 还是 `"cache"` [src/agentscope/embedding/_embedding_response.py:7-14]()。

来源：[src/agentscope/embedding/_embedding_response.py:7-14]()、[src/agentscope/embedding/_embedding_usage.py:11]()

### 嵌入输入处理流程
下图展示了自然语言空间中的输入如何经由框架，流入代码实体空间中的具体嵌入模型实现。

**嵌入输入处理流程**
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserText["UserTextString"]
        UserImage["UserImageBlock"]
    end

    subgraph "CodeEntitySpace"
        Base["EmbeddingModelBase"]
        DashScope["DashScopeEmbeddingModel"]
        OpenAI["OpenAIEmbeddingModel"]
        Gemini["GeminiEmbeddingModel"]
        Ollama["OllamaEmbeddingModel"]
        Resp["EmbeddingResponse"]
    end

    UserText --> Base
    UserImage --> Base
    Base --> DashScope
    Base --> OpenAI
    Base --> Gemini
    Base --> Ollama
    DashScope --> Resp
    OpenAI --> Resp
    Gemini --> Resp
    Ollama --> Resp
```
来源：[src/agentscope/embedding/_embedding_base.py:20-89]()、[src/agentscope/embedding/_dashscope/_model.py:91-103]()、[src/agentscope/embedding/_openai/_model.py:16-43]()、[src/agentscope/embedding/_gemini/_model.py:67-87]()、[src/agentscope/embedding/_ollama/_model.py:15-24]()

---

## 2. 提供方实现

AgentScope 支持多个模型提供方，每个提供方都针对特定的 API 约束、输入载荷与限制进行配置。

| 提供方 | 类 | 输入类型 | 特性 |
| :--- | :--- | :--- | :--- |
| **DashScope** | `DashScopeEmbeddingModel` | `str \| DataBlock \| TextBlock` | 统一的文本与多模态处理，并具备内容感知批处理 [src/agentscope/embedding/_dashscope/_model.py:91-103]()。 |
| **OpenAI** | `OpenAIEmbeddingModel` | `str \| TextBlock` | 支持 `text-embedding-3-small/large` 及兼容端点，并提供 `pass_dimensions` 控制 [src/agentscope/embedding/_openai/_model.py:16-43]()。 |
| **Gemini** | `GeminiEmbeddingModel` | `str \| TextBlock \| DataBlock` | 使用 Google 的 `genai` SDK；在 `gemini-embedding-2` 上支持多模态输入 [src/agentscope/embedding/_gemini/_model.py:67-87]()。 |
| **Ollama** | `OllamaEmbeddingModel` | `str \| TextBlock` | 通过 Ollama 支持本地模型，并使用感知主机的缓存标识符 [src/agentscope/embedding/_ollama/_model.py:15-88]()。 |

来源：[src/agentscope/embedding/_dashscope/_model.py:91-103]()、[src/agentscope/embedding/_openai/_model.py:16-43]()、[src/agentscope/embedding/_gemini/_model.py:67-87]()、[src/agentscope/embedding/_ollama/_model.py:15-88]()

### DashScope 与 Gemini 多模态嵌入
- **DashScopeEmbeddingModel**：根据模型名前缀路由请求（例如 `qwen*-vl-embedding`、`multimodal-embedding-*`）[src/agentscope/embedding/_dashscope/_model.py:31-103]()。它重写 `__call__`，通过 `_MultimodalLimits` 对图像与视频施加按模型的请求限制 [src/agentscope/embedding/_dashscope/_model.py:40-81]()，并在工作线程上执行 SDK 调用，以保持事件循环不被阻塞 [tests/embedding_dashscope_test.py:163-182]()。
- **GeminiEmbeddingModel**：为 `gemini-embedding-2` 等模型路由多模态请求 [src/agentscope/embedding/_gemini/_model.py:31-87]()。它应用受 `_MultimodalLimits` 约束的内容感知批处理，对元素、图像、视频、音频与 PDF 分别设限 [src/agentscope/embedding/_gemini/_model.py:35-87]()。

来源：[src/agentscope/embedding/_dashscope/_model.py:31-103]()、[tests/embedding_dashscope_test.py:163-182]()、[src/agentscope/embedding/_gemini/_model.py:31-87]()

### OpenAI 与 Ollama 文本嵌入
- **OpenAIEmbeddingModel**：针对速率限制、超时与连接错误实现可重试的错误处理 [src/agentscope/embedding/_openai/_model.py:104-113]()，并将 API 返回项映射回输入索引 [src/agentscope/embedding/_openai/_model.py:155-168]()。
- **OllamaEmbeddingModel**：通过 `ollama.AsyncClient` 集成本地 Ollama 模型 [src/agentscope/embedding/_ollama/_model.py:15-88]()。它把解析后的客户端基础 URL 纳入缓存标识符，以防止跨主机缓存污染 [src/agentscope/embedding/_ollama/_model.py:84-129]()。

来源：[src/agentscope/embedding/_openai/_model.py:104-168]()、[src/agentscope/embedding/_ollama/_model.py:15-129]()

---

## 3. 嵌入缓存

为消除冗余计算，AgentScope 提供了一套直接集成到模型执行流水线中的嵌入缓存架构。

- **EmbeddingCacheBase**：定义 `retrieve`、`store`、`remove` 与 `clear` 接口的抽象基类 [src/agentscope/embedding/_file_cache.py:11-134]()。
- **FileEmbeddingCache**：文件系统后端，将标识符序列化为按 SHA-256 命名的 `.npy` 二进制文件 [src/agentscope/embedding/_file_cache.py:19-48]()。它通过 `_maintain_cache_dir` 维持严格的目录边界，强制文件数量与大小限制，同时优雅地跳过超大条目 [src/agentscope/embedding/_file_cache.py:151-171]()。

来源：[src/agentscope/embedding/_file_cache.py:11-171]()

**带缓存的嵌入执行流程**
```mermaid
sequenceDiagram
    participant App as "ApplicationCode"
    participant Model as "OpenAIEmbeddingModel"
    participant Cache as "FileEmbeddingCache"
    participant API as "OpenAIAPI"

    App->>Model: "__call__(inputs)"
    Note over Model: "Batch inputs and generate identifiers"
    Model->>Cache: "retrieve(identifier=api_kwargs)"
    alt "Cache Hit"
        Cache-->>Model: "return list[list[float]]"
        Model-->>App: "EmbeddingResponse (source='cache')"
    else "Cache Miss"
        Model->>API: "client.embeddings.create(**api_kwargs)"
        API-->>Model: "return response"
        Model->>Cache: "store(identifier=api_kwargs, embeddings=embeddings)"
        Model-->>App: "EmbeddingResponse (source='api')"
    end
```
来源：[src/agentscope/embedding/_openai/_model.py:140-179]()、[src/agentscope/embedding/_dashscope/_model.py:204-245]()、[src/agentscope/embedding/_file_cache.py:16-55]()

---

## 4. 在 RAG 流水线中的使用

嵌入模型在 AgentScope 的检索增强生成（RAG）系统中，充当人类可读语言与向量索引层之间的桥梁 [src/agentscope/embedding/_embedding_base.py:20-31]()。知识库模块在两个不同阶段使用这些模型：
1. **索引**：在将原始文档块与多模态数据块保存到向量存储之前，将其转换为稠密向量记录 [src/agentscope/embedding/_embedding_base.py:20-31]()。
2. **检索**：将用户查询转换为向量表示，以执行近似最近邻相似度搜索 [src/agentscope/embedding/_embedding_base.py:20-31]()。

来源：[src/agentscope/embedding/_embedding_base.py:20-31]()

**RAG 数据流：从文本到向量空间**
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserQuery["UserQueryString"]
        RawDoc["RawDocumentString"]
        ImageDoc["MultimodalImageBlock"]
    end

    subgraph "CodeEntitySpace"
        Embedder["DashScopeEmbeddingModel"]
        Cache["FileEmbeddingCache"]
        Response["EmbeddingResponse"]
        Record["VectorRecord"]
        VDB["MilvusLiteStore"]
    end

    RawDoc --> Embedder
    UserQuery --> Embedder
    ImageDoc --> Embedder
    Embedder --> Cache
    Cache --> Embedder
    Embedder --> Response
    Response --> Record
    Record --> VDB
```
来源：[src/agentscope/embedding/_embedding_base.py:146-200]()、[src/agentscope/embedding/_dashscope/_model.py:91-103]()、[src/agentscope/embedding/_openai/_model.py:16-168]()

---
