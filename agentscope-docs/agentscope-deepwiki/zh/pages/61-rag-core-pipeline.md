# RAG 核心流水线

本文档的目的和范围是提供 AgentScope 2.0 中检索增强生成（RAG）核心流水线的全面技术规范。这包括 `KnowledgeBase` 门面 [src/agentscope/rag/_knowledge.py:44-64]()、实现 `ParserBase` 的二进制和文本文件解析器、扩展 `ChunkerBase` 并由 `ApproxTokenChunker` 实现的 token 感知分块器、通过 `VectorStoreBase` 提供的异步向量数据库抽象、标准 Pydantic 数据容器，以及库模式 RAG 示例。

来源：[src/agentscope/rag/_knowledge.py:44-64]()

## 架构概览

RAG 核心流水线建立了一个确定性的数据转换架构，该架构摄入原始文档，将其转换为文本和多模态区段，切分为受 token 限制的分块，计算稠密嵌入，并将它们持久化到异步向量数据库集合中。

### 自然语言到代码实体映射：摄入流水线

下图将自然语言通道的文档解析和分块阶段与其对应的代码实体联系起来。

**解析器与分块器数据映射**
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        Doc["RawDocument(.pdf,.txt,.pptx,.docx,.xlsx)"]
    end

    subgraph "CodeEntitySpaceProcessing"
        Parser["ParserBase.parse()"]
        Chunker["ChunkerBase.chunk()"]
    end

    subgraph "DataContainers"
        Sect["Section"]
        Chk["Chunk"]
    end

    Doc --> Parser
    Parser --> Sect
    Sect --> Chunker
    Chunker --> Chk

    style Parser stroke-width:2px
    style Chunker stroke-width:2px
```
来源：[src/agentscope/rag/_knowledge.py:44-64]()、[src/agentscope/rag/_vdb/_vector_store.py:28-52]()

### 自然语言到代码实体映射：存储与检索

下图将向量存储操作和查询执行映射到支撑它们的代码实体。

**KnowledgeBase 与 VectorStore 映射**
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        Qry["UserQueryString"]
        DocChk["ChunkPayload"]
    end

    subgraph "CodeEntitySpaceProcessing"
        KB["KnowledgeBase.search()"]
        Embed["EmbeddingModelBase.embed()"]
        VDB["VectorStoreBase.search()"]
    end

    subgraph "DataContainers"
        Rec["VectorRecord"]
        Res["VectorSearchResult"]
    end

    Qry --> Embed
    Embed --> KB
    KB --> VDB
    DocChk --> Rec
    Rec --> VDB
    VDB --> Res

    style KB stroke-width:4px
    style VDB stroke-width:2px
```
来源：[src/agentscope/rag/_knowledge.py:44-64]()、[src/agentscope/rag/_vdb/_vector_store.py:28-102]()

## KnowledgeBase 门面

`KnowledgeBase` 类充当 RAG 操作的中央协调门面 [src/agentscope/rag/_knowledge.py:44-64]()。它将嵌入模型（`EmbeddingModelBase`）与向量存储集合（`VectorStoreBase`）绑定，并通过 `metadata_filter` 支持可选的租户负载范围限定 [src/agentscope/rag/_knowledge.py:74-126]()。

`KnowledgeBase` 上的关键方法：
* `ensure_collection()`：在首次使用时幂等地创建底层向量集合 [src/agentscope/rag/_knowledge.py:163-165]()。
* `search()`：对查询字符串进行嵌入，并针对绑定的集合执行向量相似度搜索 [src/agentscope/rag/_knowledge.py:44-64]()。
* `insert_document()`：解析、分块、嵌入文档区段，并将其 upsert 到向量存储中。

来源：[src/agentscope/rag/_knowledge.py:44-165]()

## 数据容器

AgentScope 定义了严格的 Pydantic 数据容器，用于在流水线边界之间传递状态：

| 类 | 作用 | 描述 |
| :--- | :--- | :--- |
| `Section` | 解析输出 | 表示从文档中提取的连续逻辑内容块 [src/agentscope/rag/_document.py:5-8]()。 |
| `Chunk` | 分块输出 | 派生自 `Section` 的片段，包含 `content`（`TextBlock`）、源标识符、`chunk_index` 和 `total_chunks` [src/agentscope/rag/_document.py:5-8]()。 |
| `VectorRecord` | 存储单元 | 将数值 `vector` 与 `document_id` 以及底层 `Chunk` 配对，用于数据库插入 [src/agentscope/rag/_vdb/_vector_store.py:28-52]()。 |
| `VectorSearchResult` | 检索输出 | 保存匹配的 `Chunk`、归一化相关性 `score` 和 `document_id` [src/agentscope/rag/_vdb/_vector_store.py:53-76]()。 |
| `DocumentSummary` | 文档元数据 | 已索引文档的轻量级摘要，包括 `document_id`、源名称、`chunk_count` 和 `metadata` [src/agentscope/rag/_vdb/_vector_store.py:78-102]()。 |

来源：[src/agentscope/rag/_document.py:5-8]()、[src/agentscope/rag/_vdb/_vector_store.py:28-102]()

## ParserBase 实现

解析器继承 `ParserBase` [src/agentscope/rag/_parser/_base.py:1-25]()，将二进制文件或原始流转换为有序的 `Section` 对象列表。

*   **`TextParser`**：摄入纯文本文件和原始字符串 [src/agentscope/rag/_parser/__init__.py:8-10]()。
*   **`PDFParser`**：使用 `pypdf` 从 PDF 文件中提取文本 [src/agentscope/rag/_parser/_pdf.py:66-73]()，每页返回一个 `Section` [src/agentscope/rag/_parser/_pdf.py:80-88]()。
*   **`PPTParser`**：使用 `_iter_shapes()` 逐张幻灯片遍历 PowerPoint 演示文稿（`.pptx`），以处理文本、表格（`_table_to_markdown()`、`_table_to_json()`）和嵌入图像（`_extract_image_data()`）[src/agentscope/rag/_parser/_ppt.py:32-120]()。
*   **`WordParser`**：通过 `_extract_text_from_paragraph()`、`_extract_table_data()` 和图像块提取来解析 `.docx` 文件，并处理嵌套的 VML 形状和绘图节点 [src/agentscope/rag/_parser/_word.py:38-181]()。
*   **`ExcelParser`**：通过 `openpyxl` 和 `pandas` 读取工作簿（`.xlsx`/`.xls`），将工作表转换为 markdown 或 JSON 表格，并通过 `_extract_images_from_worksheet()` 提取基于锚点的工作表图像 [src/agentscope/rag/_parser/_excel.py:145-194]()。
*   **`ImageParser`**：处理图像以用于多模态 RAG 任务 [src/agentscope/rag/_parser/__init__.py:5-7]()。

来源：[src/agentscope/rag/_parser/_base.py:1-25]()、[src/agentscope/rag/_parser/_word.py:38-181]()、[src/agentscope/rag/_parser/_ppt.py:32-120]()、[src/agentscope/rag/_parser/_excel.py:145-194]()、[src/agentscope/rag/_parser/_pdf.py:66-73]()

## ChunkerBase 与 ApproxTokenChunker

分块器实现继承 `ChunkerBase`，将 `Section` 实例切分为符合 LLM 上下文要求的 `Chunk` 对象，且不跨越区段边界 [src/agentscope/rag/_chunker/_base.py:26-54]()。
*   **`ApproxTokenChunker`**：通过 UTF-8 字节长度除法启发式地估算 token 长度，以将文本流分组为分块，同时管理滑动重叠窗口，并将 `DataBlock` 实例原样传递 [src/agentscope/rag/_chunker/_approx_token_chunker.py:20-67]()。

来源：[src/agentscope/rag/_chunker/_base.py:26-54]()、[src/agentscope/rag/_chunker/_approx_token_chunker.py:20-67]()

## VectorStoreBase 与后端

`VectorStoreBase` 为向量索引、集合生命周期管理和相似度搜索提供异步抽象 [src/agentscope/rag/_vdb/_vector_store.py:104-194]()。

具体数据库后端：
*   **`QdrantStore`**：封装 `AsyncQdrantClient`，支持内存（`:memory:`）、本地磁盘（`path`）和远程服务器（`url`）部署，并使用确定性点 ID [src/agentscope/rag/_vdb/_qdrant.py:32-57]()。
*   **`MilvusLiteStore`**：利用 `pymilvus` 和 `MilvusClient` 进行本地基于文件的向量存储（`.db`），支持 `COSINE`、`IP` 和 `L2` 度量，并自动初始化集合 [src/agentscope/rag/_vdb/_milvus_lite.py:26-44]()。
*   **`MongoDBStore`**：使用 `pymongo.AsyncMongoClient` 实现 MongoDB Vector Search（`$vectorSearch`），支持负载元数据过滤和声明的 `filter_fields` [src/agentscope/rag/_vdb/_mongodb.py:31-63]()。
*   **`ElasticsearchStore`**：集成 Elasticsearch，用于具有批量操作的稠密向量近似最近邻查询 [src/agentscope/rag/_vdb/_elasticsearch.py:20-32]()。它使用 `num_candidates` 控制 HNSW 搜索性能，并使用 `refresh` 控制写入策略 [src/agentscope/rag/_vdb/_elasticsearch.py:33-58]()。

来源：[src/agentscope/rag/_vdb/_vector_store.py:104-194]()、[src/agentscope/rag/_vdb/_qdrant.py:32-57]()、[src/agentscope/rag/_vdb/_milvus_lite.py:26-44]()、[src/agentscope/rag/_vdb/_mongodb.py:31-63]()、[src/agentscope/rag/_vdb/_elasticsearch.py:20-58]()

## 流水线数据流与序列

以下序列图概述了文档索引和向量相似度搜索期间组件之间的执行流程，将自然语言摄入映射到存储的向量记录。

**索引与搜索序列**
```mermaid
sequenceDiagram
    participant User
    participant KB as "KnowledgeBase"
    participant P as "ParserBase"
    participant C as "ChunkerBase"
    participant M as "EmbeddingModelBase"
    participant V as "VectorStoreBase"

    User->>KB: "index_file(file_path)"
    KB->>P: "parse(file_path)"
    P-->>KB: "List[Section]"
    KB->>C: "chunk(sections)"
    C-->>KB: "List[Chunk]"
    KB->>M: "embed(chunk_texts)"
    M-->>KB: "List[vectors]"
    KB->>V: "insert(VectorRecords)"
    
    User->>KB: "search(query, top_k)"
    KB->>M: "embed(query)"
    M-->>KB: "query_vector"
    KB->>V: "search(query_vector, top_k)"
    V-->>KB: "List[VectorSearchResult]"
    KB-->>User: "List[VectorSearchResult]"
```
来源：[src/agentscope/rag/_knowledge.py:44-165]()、[src/agentscope/rag/_vdb/_vector_store.py:104-194]()

## RAG 使用示例

`examples/rag/` 下的示例展示了库模式用法：
*   **手动组合**：组合解析器、分块器、嵌入模型和向量存储（`QdrantStore`、`MilvusLiteStore`、`MongoDBStore`、`ElasticsearchStore`）以解析和查询文件 [examples/rag/README.md:3-10]()。
*   **智能体集成**：通过 `RAGMiddleware` 将 `KnowledgeBase` 实例绑定到智能体，支持**静态模式**（自动注入上下文提示块）和**智能体模式**（动态 `search_knowledge` 工具调用）[examples/rag/README.md:8-8]()。

来源：[examples/rag/README.md:1-10]()

---
