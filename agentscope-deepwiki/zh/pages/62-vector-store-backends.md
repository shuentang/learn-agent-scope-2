# 向量存储后端

本页介绍 AgentScope 中用于检索增强生成（RAG）的所有 `VectorStoreBase` 实现：`QdrantStore`、`MilvusLiteStore`、`MongoDBStore` 和 `ElasticsearchStore`，以及它们对应的可选依赖附加项 [src/agentscope/rag/__init__.py:18-27]()。

来源：[src/agentscope/rag/__init__.py:18-27]()

---

## QdrantStore

`QdrantStore` 为 Qdrant 这一向量相似度搜索引擎提供异步接口，利用 `AsyncQdrantClient` 实现非阻塞执行 [src/agentscope/rag/_vdb/_qdrant.py:4-7]()。

### 可选依赖
要使用 `QdrantStore`，请安装 `vdb-qdrant` 可选依赖 [pyproject.toml:127-127]()：
```bash
pip install "agentscope[vdb-qdrant]"
```
这会安装 `qdrant-client` 包 [pyproject.toml:127-127]()。

来源：[pyproject.toml:127-127]()

### 初始化与配置
`QdrantStore` 可以使用 `location`、`url` 或 `path` 参数初始化，以指定实例模式（内存、本地文件或远程服务器），并支持 `api_key` 和自定义 `distance` 度量 [src/agentscope/rag/_vdb/_qdrant.py:58-93]()。

```python
from agentscope.rag import QdrantStore

store = QdrantStore(location=":memory:")
```

`get_client()` 方法会延迟创建并缓存 `AsyncQdrantClient` [src/agentscope/rag/_vdb/_qdrant.py:95-112]()。

来源：[src/agentscope/rag/_vdb/_qdrant.py:58-112]()

### 数据流与架构

标题：“QdrantStore 数据流”
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["SourceDocumentChunks"] --> CH["Chunk"]
    end

    subgraph "CodeEntitySpace"
        CH --> VR["VectorRecord"]
        VR --> QS["QdrantStore.insert"]
        QS --> AQ["AsyncQdrantClient.upsert"]
    end

    subgraph "StorageSpace"
        AQ --> DB["QdrantCollectionPoints"]
    end
```
来源：[src/agentscope/rag/_vdb/_qdrant.py:183-201]()、[src/agentscope/rag/_vdb/_vector_store.py:28-51]()

---

## MilvusLiteStore

`MilvusLiteStore` 专为本地开发和轻量级 RAG 工作负载设计，由 `pymilvus` `MilvusClient` 提供支持，在 Python 进程内运行 Milvus Lite [src/agentscope/rag/_vdb/_milvus_lite.py:2-7]()。

### 可选依赖
使用 `vdb-milvus` 安装 [pyproject.toml:129-132]()：
```bash
pip install "agentscope[vdb-milvus]"
```
这会安装 `pymilvus` 和 `milvus_lite` [pyproject.toml:129-132]()。

来源：[pyproject.toml:129-132]()

### 初始化与 Schema
使用本地 `.db` 文件路径或远程端点 URI 初始化 [src/agentscope/rag/_vdb/_milvus_lite.py:45-77]()。集合包含 `id`、`vector`、`document_id`、`chunk` 和 `metadata` 的 schema 字段 [src/agentscope/rag/_vdb/_milvus_lite.py:133-160]()。

标题：“MilvusLiteStore 插入流程”
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["RawDocumentText"] --> CH["Chunk"]
    end

    subgraph "CodeEntitySpace"
        CH --> VR["VectorRecord"]
        VR --> MLS["MilvusLiteStore.insert"]
        MLS --> MC["MilvusClient.insert"]
    end

    subgraph "StorageSpace"
        MC --> DB["SQLiteBackedMilvusFile"]
    end
```
来源：[src/agentscope/rag/_vdb/_milvus_lite.py:108-175]()、[src/agentscope/rag/_vdb/_milvus_lite.py:195-201]()、[src/agentscope/rag/_vdb/_vector_store.py:28-51]()

---

## MongoDBStore

`MongoDBStore` 通过 `pymongo.AsyncMongoClient` 与 MongoDB Vector Search 集成 [src/agentscope/rag/_vdb/_mongodb.py:2-6]()。

### 可选依赖
使用 `vdb-mongodb` 安装 [pyproject.toml:133-133]()：
```bash
pip install "agentscope[vdb-mongodb]"
```
这会安装 `pymongo>=4.7` [pyproject.toml:133-133]()。

来源：[pyproject.toml:133-133]()

### 初始化与配置
需要 `uri`、`database` 以及用于元数据过滤的已声明 `filter_fields` [src/agentscope/rag/_vdb/_mongodb.py:65-99]()。

标题：“MongoDBStore 搜索流程”
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        Q["UserQueryText"] --> EM["EmbeddingModelBase.embed_text"]
    end

    subgraph "CodeEntitySpace"
        EM --> QV["QueryVector"]
        QV --> MS["MongoDBStore.search"]
        MS --> AC["AsyncMongoClient.aggregate"]
    end

    subgraph "StorageSpace"
        AC --> DB["MongoDBAtlasOrReplicaSet"]
    end
```
来源：[src/agentscope/rag/_vdb/_mongodb.py:65-122]()、[src/agentscope/rag/_vdb/_mongodb.py:250-258]()

---

## ElasticsearchStore

`ElasticsearchStore` 使用 `AsyncElasticsearch` 在 Elasticsearch 稠密向量索引上提供向量搜索能力 [src/agentscope/rag/_vdb/_elasticsearch.py:2-27]()。

### 可选依赖
使用 `vdb-elasticsearch` 安装 [pyproject.toml:134-134]()：
```bash
pip install "agentscope[vdb-elasticsearch]"
```
这会安装 `elasticsearch[async]>=8.12` [pyproject.toml:134-134]()。

来源：[pyproject.toml:134-134]()

### 初始化与配置
使用 `hosts`、`num_candidates`、`refresh` 和可选的 `client_kwargs` 初始化 [src/agentscope/rag/_vdb/_elasticsearch.py:33-64]()。

标题：“ElasticsearchStore 数据流”
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["DocumentChunkText"] --> CH["Chunk"]
    end

    subgraph "CodeEntitySpace"
        CH --> VR["VectorRecord"]
        VR --> ES["ElasticsearchStore.insert"]
        ES --> AE["AsyncElasticsearch.bulk"]
    end

    subgraph "StorageSpace"
        AE --> DB["ElasticsearchIndex"]
    end
```
来源：[src/agentscope/rag/_vdb/_elasticsearch.py:33-76]()、[src/agentscope/rag/_vdb/_elasticsearch.py:119-161]()、[src/agentscope/rag/_vdb/_vector_store.py:28-51]()

---

## 可选依赖附加项参考

| 向量存储后端 | pyproject.toml 附加项 | 包要求 | 源类 |
| --- | --- | --- | --- |
| Qdrant | `vdb-qdrant` [pyproject.toml:127-127]() | `qdrant-client` | `QdrantStore` [src/agentscope/rag/_vdb/_qdrant.py:32-32]() |
| Milvus Lite | `vdb-milvus` [pyproject.toml:129-132]() | `pymilvus>=2.4.0`、`milvus-lite>=3.1.0` | `MilvusLiteStore` [src/agentscope/rag/_vdb/_milvus_lite.py:26-26]() |
| MongoDB | `vdb-mongodb` [pyproject.toml:133-133]() | `pymongo>=4.7` | `MongoDBStore` [src/agentscope/rag/_vdb/_mongodb.py:31-31]() |
| Elasticsearch | `vdb-elasticsearch` [pyproject.toml:134-134]() | `elasticsearch[async]>=8.12` | `ElasticsearchStore` [src/agentscope/rag/_vdb/_elasticsearch.py:20-20]() |

来源：[pyproject.toml:127-134]()、[src/agentscope/rag/_vdb/__init__.py:1-24]()

---
