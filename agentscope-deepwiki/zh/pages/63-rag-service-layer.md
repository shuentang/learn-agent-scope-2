# RAG 服务层

RAG 服务层为检索增强生成提供了一个生产就绪的多租户编排环境。RAG 核心流水线负责库模式的解析和搜索逻辑，而服务层则管理文档生命周期、通过消息总线进行异步索引、向量集合的持久化存储以及原始文档 Blob 管理。

来源：[src/agentscope/app/_service/_knowledge_base.py:2-19]()

---

## 1. 架构概览与组件映射

服务层构建在分布式任务队列模型之上，将 HTTP 请求（例如文档上传）与计算密集型的嵌入和索引任务解耦。

### 核心服务组件

1.  **`KnowledgeBaseService`**：协调持久化、Blob 存储、消息总线分发和资源访问策略 [src/agentscope/app/_service/_knowledge_base.py:58-77]()。
2.  **`KnowledgeBaseManagerBase` / `CollectionPerKbManager`**：管理逻辑知识库与物理向量存储集合之间的映射 [src/agentscope/app/rag/knowledge_base_manager/_collection_per_kb.py:31-38]()。
3.  **`BlobStoreBase` / `LocalBlobStore`**：持久存储抽象，在上传后保存原始文档字节，直到索引完成 [src/agentscope/app/rag/blob_store/__init__.py:1-12]()。
4.  **`IndexWorker` 与 `IndexSweeper`**：驱动解析、分块和嵌入的后台工作进程 [src/agentscope/app/_service/_index_worker.py:105-113]()，受存储支持的租约保护，并由 `IndexSweeper` 管理以处理崩溃的工作进程。

### RAG 服务实体映射（自然语言空间到代码实体空间）

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL_Create["CreateKnowledgeBase"]
        NL_Upload["UploadDocument"]
        NL_Search["VectorSimilaritySearch"]
    end

    subgraph "CodeEntitySpace"
        R1["POST_/knowledge_bases"] --> KB_S["KnowledgeBaseService.create_knowledge_base"]
        R2["POST_/knowledge_bases/{id}/documents"] --> KB_S["KnowledgeBaseService.upload_document"]
        R3["POST_/knowledge_bases/{id}/search"] --> KB_S["KnowledgeBaseService.search_knowledge_base"]
        
        KB_S --> BUS["enqueue_index_task"]
        KB_S -- "saves bytes to" --> BLOB["BlobStoreBase"]
        
        WORKER["IndexWorker.process"] -- "consumes via" --> CONSUMER["IndexTaskConsumer"]
        SWEEPER["IndexSweeper"] -- "polls" --> STORAGE["StorageBase"]
        SWEEPER -- "re-enqueues to" --> BUS
    end

    NL_Create --> R1
    NL_Upload --> R2
    NL_Search --> R3
```
来源：[src/agentscope/app/_service/_knowledge_base.py:70-115]()、[src/agentscope/app/_service/_index_worker.py:4-22]()、[src/agentscope/app/_router/_knowledge_base.py:69-87]()

### 后台工作进程架构桥接

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL_Bootstrap["BootstrapWorkerDeployment"]
        NL_TaskExecution["ExecuteIndexingPipeline"]
    end

    subgraph "CodeEntitySpace"
        B["agentscope.app.rag.index_worker.__main__.main"] --> R["_resolve(AGENTSCOPE_WORKER_BOOTSTRAP)"]
        R --> RUN["run_worker"]
        RUN --> WORKER_CLASS["IndexWorker"]
        WORKER_CLASS --> NORM["_build_parser_registry"]
        WORKER_CLASS --> PROC["IndexWorker.process"]
        PROC --> LEASE["acquire_knowledge_document_lease"]
        PROC --> PIPE["IndexWorker._run_pipeline"]
    end

    NL_Bootstrap --> B
    NL_TaskExecution --> PROC
```
来源：[src/agentscope/app/rag/index_worker/__main__.py:53-107]()、[src/agentscope/app/_service/_index_worker.py:46-113]()

---

## 2. 文档生命周期与异步索引

当通过 `knowledge_base_router` 上传文档时，服务模式编排可确保处理异步进行，而不会阻塞 API 线程。

### 上传与索引流水线

1.  **摄入**：`KnowledgeBaseService.upload_document` 接收文件流，将原始字节保存到 `BlobStoreBase`，并创建一个状态为 `pending` 的 `KnowledgeDocumentRecord` [src/agentscope/app/_service/_knowledge_base.py:236-283]()。
2.  **任务分发**：通过 `enqueue_index_task` 将任务发布到 `MessageBus` [src/agentscope/app/_service/_knowledge_base.py:91-96]()。
3.  **消费**：`IndexTaskConsumer` 从队列中取出任务并调用 `IndexWorker.process` [src/agentscope/app/_service/_index_worker.py:105-113]()。
4.  **处理**：工作进程将文档依次转换为 `parsing`、`chunking` 和 `indexing` 状态 [src/agentscope/app/_service/_index_worker.py:10-15]()。它通过存储 CAS 获取处理租约，以强制执行互斥 [src/agentscope/app/_service/_index_worker.py:7-8]()。
5.  **解析器规范化**：`_build_parser_registry` 接受列表（使用后者优先的覆盖规则扩展 `supported_media_types`）或字典（原样自定义路由表）[src/agentscope/app/_service/_index_worker.py:46-102]()。内容类型会被规范化并去除参数 [tests/index_worker_content_type_test.py:120-128]()。
6.  **完成**：工作进程嵌入分块，并通过 `KnowledgeBase` 将其写入向量存储，同时将记录更新为 `ready` 或 `error` [src/agentscope/app/_service/_index_worker.py:10-15]()。

### 索引数据流

```mermaid
sequenceDiagram
    participant Client as "Client"
    participant Router as "knowledge_base_router"
    participant KB_Service as "KnowledgeBaseService"
    participant Bus as "MessageBus"
    participant Worker as "IndexWorker"
    participant KB_Core as "KnowledgeBase"

    Client->>Router: "POST /documents (Upload)"
    Router->>KB_Service: "upload_document()"
    KB_Service->>KB_Service: "Persist KnowledgeDocumentRecord (pending)"
    KB_Service->>Bus: "enqueue_index_task()"
    KB_Service-->>Client: "201 Created (document_id)"

    loop Background Processing
        Worker->>Bus: "Consume Task"
        Worker->>Worker: "acquire_lease()"
        Worker->>Worker: "Set status='parsing'"
        Worker->>Worker: "Parse & Chunk"
        Worker->>KB_Core: "insert_document()"
        KB_Core->>Worker: "Success"
        Worker->>Worker: "Set status='ready', chunk_count=N"
        Worker->>Worker: "release_lease()"
    end
```
来源：[src/agentscope/app/_service/_index_worker.py:4-22]()、[src/agentscope/app/_service/_knowledge_base.py:236-283]()、[tests/index_worker_lease_test.py:140-150]()

### 租约与心跳机制

为防止工作进程挂起或崩溃时发生重复处理：
*   **获取**：在运行流水线之前，工作进程在存储中获取租约 [tests/index_worker_lease_test.py:32-38]()。
*   **心跳**：后台任务通过 `renew_knowledge_document_lease` 定期续租 [tests/index_worker_lease_test.py:40-49]()。
*   **取消**：如果租约续期返回 `False`（表明租约已被 `IndexSweeper` 认领），工作进程会立即中止执行 [tests/index_worker_lease_test.py:140-147]()。工作进程还会将文档标记为 `error` 状态，并包含原因“Lost lease” [tests/index_worker_lease_test.py:173-176]()。

来源：[src/agentscope/app/_service/_index_worker.py:4-22]()、[tests/index_worker_lease_test.py:1-77]()

---

## 3. 服务组件与存储层

### `KnowledgeBaseService` 与 `CollectionPerKbManager`

*   `KnowledgeBaseService` 充当 CRUD 操作、搜索路由和生命周期状态的服务模式编排器 [src/agentscope/app/_service/_knowledge_base.py:58-67]()。
*   `CollectionPerKbManager` 为每个知识库创建专用向量集合（`kb_<uuid>`），并实现 `DimensionPolicy` 契约 [src/agentscope/app/rag/knowledge_base_manager/_collection_per_kb.py:31-97]()。

### BlobStore 基类与实现

上传期间，原始文件通过 `BlobStoreBase` 实现（`LocalBlobStore` 和 `S3BlobStore`）持久化，并以 1 MiB 块（`_READ_CHUNK`）流式传输数据，以防止内存耗尽 [src/agentscope/app/_service/_index_worker.py:41-43]()。

来源：[src/agentscope/app/_service/_knowledge_base.py:70-115]()、[src/agentscope/app/rag/knowledge_base_manager/_collection_per_kb.py:31-97]()

---

## 4. REST 端点（`knowledge_base_router`）

HTTP API 在 `/knowledge_bases` 下暴露端点，这些端点直接映射到 `KnowledgeBaseService` 方法：

| 端点 | 方法 | 描述 |
| :--- | :--- | :--- |
| `/knowledge_bases/` | `POST` | 创建新的知识库 [src/agentscope/app/_router/_knowledge_base.py:76-87]() |
| `/knowledge_bases/` | `GET` | 分页列出可见的知识库 |
| `/knowledge_bases/{id}/documents` | `POST` | 上传文档以进行后台索引 |
| `/knowledge_bases/{id}/documents` | `GET` | 分页列出已上传的文档 |
| `/knowledge_bases/{id}/search` | `POST` | 对知识库执行向量相似度搜索 |

来源：[src/agentscope/app/_router/_knowledge_base.py:69-87]()

---

## 5. 前端集成与 Web UI 面板

基于 React 的 Web UI 提供用于管理知识库和监控文档流水线的工具：

*   **`KnowledgeDocumentsPanel`**：使用 `useKnowledgeDocuments` 渲染服务端文档和进行中的上传任务的组合视图 [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:31-38]()、[examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:16-47]()。
    *   它定义了一个 `Row` 类型，用于表示服务端文档（`kind: 'server'`）或本地上传任务（`kind: 'local'`）[examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:36-38]()。
    *   `StatusBadge` 组件以可视方式指示上传或索引过程的当前阶段，包括 `queued`、`uploading`、`pending`、`parsing`、`chunking`、`indexing`、`ready`、`error` 和 `cancelled` [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:54-90]()。
    *   进度要么以字节级形式显示（适用于 `uploading`），要么根据其他状态以粗略的阶段推导值显示 [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:125-149]()。
*   **`DocumentDetailDrawer`**：提供 `ready` 文档的详细视图，包括其已索引分块和原始文件预览 [examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:58-61]()。
    *   它使用“Chunks”和“Preview”选项卡 [examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:79-87]()。
    *   “Chunks”选项卡分页显示 `KnowledgeChunk` 对象，并处理向量存储不支持分块列表的情况 [examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:120-167]()。
    *   “Preview”选项卡尝试为某些图像和文本类型内联渲染内容，对于其他类型或大文件则回退到下载选项 [examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:35-43]()。
*   **API 客户端**：`knowledgeBaseApi` 处理分页列表、schema 发现以及带进度报告的基于 XHR 的文件上传 [examples/web_ui/frontend/src/api/knowledgeBase.ts:86-153]()。
    *   `uploadDocumentXhr` 函数使用 `XMLHttpRequest` 为文件上传提供字节级进度更新，而 `fetch` API 原生不支持此功能 [examples/web_ui/frontend/src/api/knowledgeBase.ts:86-153]()。
    *   `fetchAllPages` 是一个实用函数，用于将分页 API 端点全部拉取到单个扁平数组中，确保无论页数多少都能检索所有项目 [examples/web_ui/frontend/src/api/knowledgeBase.ts:45-54]()。

来源：[examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:31-52]()、[examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:16-47]()、[examples/web_ui/frontend/src/api/knowledgeBase.ts:158-220]()、[examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:1-362]()

---
