# RAG 系统

AgentScope 中的检索增强生成（RAG）系统提供了一个模块化框架，用于借助外部语料增强智能体的能力。它支持两种主要运行模式：**库模式（Library Mode）**，开发者直接在本地脚本中组合核心流水线 [examples/rag/README.md:3-3]()；以及**服务模式（Service Mode）**，通过分布式服务层管理知识，并具备异步后台索引和 RESTful API。

有关深入技术细节，请参阅子页面：
- RAG 核心流水线：参见 [RAG 核心流水线](#10.1)
- 向量存储后端：参见 [向量存储后端](#10.2)
- RAG 服务层：参见 [RAG 服务层](#10.3)
- RAGMiddleware：参见 [RAGMiddleware](#10.4)

---

## 1. 系统架构与核心组件

RAG 架构通过专用组件将原始文本和文件映射为稠密向量嵌入，从而在非结构化文档数据与智能体推理之间建立桥梁。

### 图 1：RAG 自然语言到代码实体映射
```mermaid
graph TD
    subgraph NaturalLanguageSpace["Natural Language Space"]
        Doc["Documents(PDF,PPTX,XLSX,DOCX,TXT)"]
        Query["UserQuery"]
        Context["RetrievedContext"]
    end

    subgraph CodeEntitySpaceLibraryMode["Code Entity Space (Library Mode)"]
        ParserBase["ParserBase(PDFParser,ExcelParser,WordParser,ImageParser)"]
        ChunkerBase["ChunkerBase(ApproxTokenChunker)"]
        VectorStoreBase["VectorStoreBase(QdrantStore,MilvusLiteStore,MongoDBStore,ElasticsearchStore)"]
        KnowledgeBase["KnowledgeBase"]
    end

    subgraph CodeEntitySpaceServiceMode["Code Entity Space (Service Mode)"]
        KBS["KnowledgeBaseService"]
        Worker["IndexWorker"]
        Router["knowledge_base_router"]
        Blob["BlobStoreBase(LocalBlobStore,S3BlobStore)"]
    end

    Doc --> ParserBase
    ParserBase --> ChunkerBase
    ChunkerBase --> VectorStoreBase
    KnowledgeBase --> VectorStoreBase
    Query --> KnowledgeBase
    KnowledgeBase --> Context
    
    Router --> KBS
    KBS --> Worker
    KBS --> Blob
    Worker --> VectorStoreBase
```
来源：[src/agentscope/rag/__init__.py:4-28]()、[src/agentscope/rag/_vdb/__init__.py:4-13]()、[examples/rag/README.md:1-10]()

`agentscope.rag` 中定义的核心构建块负责管理数据容器和处理单元：

| 组件 | 代码实体 | 职责 |
| :--- | :--- | :--- |
| **门面** | `KnowledgeBase` | 用于索引和搜索的高层接口 [src/agentscope/rag/__init__.py:28-28]()。 |
| **解析器** | `ParserBase` | 从异构文件格式中提取内容 [src/agentscope/rag/__init__.py:9-17]()。 |
| **分块器** | `ChunkerBase` | 将文本切分为片段（例如 `ApproxTokenChunker`）[src/agentscope/rag/__init__.py:4-4]()。 |
| **存储** | `VectorStoreBase` | 管理向量嵌入和元数据 [src/agentscope/rag/_vdb/__init__.py:4-13]()。 |
| **数据模型** | `Section`、`Chunk`、`VectorRecord`、`VectorSearchResult`、`DocumentSummary` | 用于文档区段、分块和向量记录的结构化容器 [src/agentscope/rag/__init__.py:5-24]()。 |

来源：[src/agentscope/rag/__init__.py:4-51]()、[src/agentscope/rag/_vdb/__init__.py:4-24]()

有关库模式流水线的实现细节，参见 [RAG 核心流水线](#10.1)。有关向量存储后端（`QdrantStore` [src/agentscope/rag/_vdb/__init__.py:24]()、`MilvusLiteStore` [src/agentscope/rag/_vdb/__init__.py:21-21]()、`MongoDBStore` [src/agentscope/rag/_vdb/__init__.py:24]()、`ElasticsearchStore` [src/agentscope/rag/_vdb/__init__.py:20-20]()）的信息，参见 [向量存储后端](#10.2)。

---

## 2. 向量存储后端概览

AgentScope 将向量操作抽象到 `VectorStoreBase` 之后，从而可根据基础设施需求无缝集成各种向量数据库。

- **Qdrant**：通过 `QdrantStore` 支持内存（`:memory:`）和持久化客户端存储 [src/agentscope/rag/_vdb/__init__.py:24]()。
- **Milvus Lite**：通过 `MilvusLiteStore` 提供由本地文件支持的向量数据库 [src/agentscope/rag/_vdb/__init__.py:21-21]()。
- **MongoDB**：通过 `MongoDBStore` 利用 MongoDB Vector Search（`$vectorSearch`）[src/agentscope/rag/_vdb/__init__.py:24]()。
- **Elasticsearch**：通过 `ElasticsearchStore` 提供具有近似 kNN 搜索的稠密向量索引 [src/agentscope/rag/_vdb/__init__.py:20-20]()、[src/agentscope/rag/_vdb/_elasticsearch.py:20-31]()。

有关详细配置参数、连接字符串和后端特定要求，参见 [向量存储后端](#10.2)。

来源：[src/agentscope/rag/_vdb/__init__.py:4-24]()、[src/agentscope/rag/_vdb/_elasticsearch.py:20-31]()

---

## 3. 面向服务的 RAG 层

面向多租户和生产环境，AgentScope 提供了一种服务层实现，可卸载繁重的索引任务，并通过 `knowledge_base_router` 管理文档持久化。

*   **KnowledgeBaseService**：通过 HTTP 协调文档 CRUD 生命周期和搜索操作。
*   **异步索引**：利用 `IndexWorker` 和 `IndexSweeper` 在后台解析和嵌入文件，而不阻塞执行线程。
*   **Blob 存储**：`BlobStoreBase` 实现（`LocalBlobStore` 或 `S3BlobStore`）负责处理上传资产的原始字节存储。
*   **管理**：`KnowledgeBaseManagerBase`（例如 `CollectionPerKbManager`）处理集合映射和维度策略。

有关架构细节、端点规范和 Web UI 集成，参见 [RAG 服务层](#10.3)。

来源：[pyproject.toml:67-74]()、[pyproject.toml:79-84]()

---

## 4. 通过 RAGMiddleware 实现智能体集成

与智能体推理循环的集成通过 `RAGMiddleware` 实现。知识库可以以两种运行模式暴露给智能体：

1.  **静态模式**：根据用户提示自动检索上下文，并在智能体推理之前将其作为 `HintBlock` 注入 [examples/rag/README.md:8-8]()。
2.  **智能体模式（Agentic Mode）**：暴露 `search_knowledge` 工具，使智能体能够动态决定何时检索以及检索什么 [examples/rag/README.md:8-8]()。

### 图 2：智能体与 RAG 交互流程
```mermaid
sequenceDiagram
    participant Agent as "Agent"
    participant RAGMiddleware as "RAGMiddleware"
    participant KnowledgeBase as "KnowledgeBase"
    participant VectorStoreBase as "VectorStoreBase"

    Agent->>RAGMiddleware: "on_reasoning()"
    RAGMiddleware->>KnowledgeBase: "search(query, top_k)"
    KnowledgeBase->>VectorStoreBase: "search(collection, query_vector, top_k)"
    VectorStoreBase-->>KnowledgeBase: "list[VectorSearchResult]"
    KnowledgeBase-->>RAGMiddleware: "list[Chunk]"
    RAGMiddleware->>Agent: "Inject HintBlock"
    Note over Agent: "Agent reasons with retrieved context"
```
来源：[src/agentscope/rag/__init__.py:28-28]()、[examples/rag/README.md:7-8]()

有关配置参数、`SearchConfig` 规范和事件发射的信息，参见 [RAGMiddleware](#10.4)。

来源：[src/agentscope/rag/__init__.py:28-28]()、[examples/rag/README.md:7-8]()

---

## 5. 依赖与安装

使用 RAG 框架需要安装 `pyproject.toml` 中声明的相应可选依赖附加项。

| 附加项 | 用途 | 依赖 |
| :--- | :--- | :--- |
| `rag` | 文档解析器 | `pypdf`、`python-pptx`、`python-docx`、`openpyxl`、`pandas` [pyproject.toml:137-144]() |
| `vdb-qdrant` | Qdrant 向量存储 | `qdrant-client` [pyproject.toml:128-128]() |
| `vdb-milvus` | Milvus Lite 存储 | `pymilvus`、`milvus-lite` [pyproject.toml:129-132]() |
| `vdb-mongodb` | MongoDB 向量搜索 | `pymongo>=4.7` [pyproject.toml:133-133]() |
| `vdb-elasticsearch` | Elasticsearch 后端 | `elasticsearch[async]` [pyproject.toml:134-134]() |
| `storage-s3` | 兼容 S3 的 Blob 存储 | `aioboto3` [pyproject.toml:84-84]() |

```bash
# Example installation for full RAG and local vector store support
pip install "agentscope[rag,vdb-milvus]"
```

来源：[pyproject.toml:84-84]()、[pyproject.toml:128-144]()、[examples/rag/README.md:12-32]()

---
