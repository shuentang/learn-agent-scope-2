# 高级第 3 课：RAG 服务化补完

## 这节课解决什么问题

初级第 4 课证明了一条真实 SAE 记录可以完成 `Excel → Embedding → Milvus → RAGMiddleware → Agent`。
本课把这条单次链路扩展为可中断、可恢复、可评估的索引服务。

本课只处理公共 SAE 知识。用户偏好和对话事实继续由 Mem0 管理。

## 先看全局流程

```text
sae_yaml_export.xlsx
        │  读取、校验 code、生成 Chunk
        ▼
lesson_app/checkpoint.py
        │  记录文件哈希、Embedding 配置、成功批次
        ▼
DashScope Embedding
        │  每批默认 10 条；失败按类型有限重试
        ▼
Milvus: dtc_sae_lesson3_v1
        │  document_id + chunk_index 生成稳定 ID，upsert 幂等写入
        ▼
search / ask / evaluate
        │
        ├─ DTC 查询：metadata.code 精确过滤
        └─ 自然语言：相似度阈值 0.65
        ▼
引用：code、source_file、source_row、score
```

`checkpoint.sqlite3` 只在一个批次已经成功写入 Milvus 后记录完成状态。程序中断时，下一次 `resume` 跳过已确认批次，重新执行未确认批次。Milvus 的稳定主键使重放操作覆盖旧记录。

## 先读哪些代码

1. `lesson_app/config.py`：确认数据路径、collection、批次大小和重试参数从哪里读取。
2. `lesson_app/knowledge.py`：查看 Excel 如何变成带来源 metadata 的 `Chunk`。
3. `lesson_app/checkpoint.py`：查看检查点怎样拒绝不同 Excel、Embedding 或 collection。
4. `lesson_app/service.py`：查看批处理、重试、Milvus 写入、检索和 Agent 回答。
5. `lesson.py`：查看命令如何调用这些功能。

源码依据：

- `agentscope/rag/_knowledge.py::KnowledgeBase.insert_document`：将 Chunk Embedding 后交给 VectorStore。
- `agentscope/rag/_vdb/_milvus_lite.py::MilvusLiteStore.insert`：以 `(document_id, chunk_index)` 计算稳定 ID 并调用 Milvus `upsert`。
- `agentscope/rag/_knowledge.py::KnowledgeBase.search`：并发查询、去重、排序和阈值过滤。

## 运行前准备

从 `agentscope/` 目录执行，使用项目虚拟环境：

```powershell
$env:PYTHONPATH = "$PWD\src"
.venv\Scripts\python.exe -m unittest discover -s ..\high_lessons\lesson_03_rag_service -p test_lesson.py -q
.venv\Scripts\python.exe ..\high_lessons\lesson_03_rag_service\lesson.py --mode preflight
```

`preflight` 预期输出：

- `excel_rows` 为 `9533`。
- `collection` 为 `dtc_sae_lesson3_v1`。
- `collection_exists` 首次为 `false`，索引后为 `true`。
- 输出不会显示 API key、Milvus token 或完整连接信息。

`.env` 需要已有 `LLM_*`、`DASHSCOPE_*`、`MILVUS_*` 配置。Docker、Milvus 和 Redis 必须已经启动。Redis 是本机服务健康检查项；本课不启动 RedisMessageBus。

## 按顺序运行实验

### 1. 单条真实数据

```powershell
.venv\Scripts\python.exe ..\high_lessons\lesson_03_rag_service\lesson.py --mode index --code P0302
.venv\Scripts\python.exe ..\high_lessons\lesson_03_rag_service\lesson.py --mode search --question "P0302 的含义是什么？"
```

第一条命令只写入 P0302，不建立全量检查点。第二条命令预期返回 `status: matched`，并在 `citations` 中看到 `P0302`、Excel 来源文件、行号和分数。

### 2. 小批次与恢复

把 `.env` 或当前终端环境中的 `LESSON3_BATCH_SIZE` 设为小值，例如 `10`，再执行：

```powershell
.venv\Scripts\python.exe ..\high_lessons\lesson_03_rag_service\lesson.py --mode index
.venv\Scripts\python.exe ..\high_lessons\lesson_03_rag_service\lesson.py --mode resume
```

第一次会建立 `runtime/index_checkpoint.sqlite3`。若第一次中断，`resume` 只处理未完成批次；若已经完成，输出的 `completed_batches` 为 `0`，`skipped_batches` 为全部批次数。

检查点同时绑定 Excel SHA-256、Embedding 模型和维度、collection、总 Chunk 数。任何一项变化都会终止运行，防止新旧数据混入。

### 3. 全量索引

```powershell
.venv\Scripts\python.exe ..\high_lessons\lesson_03_rag_service\lesson.py --mode resume
```

默认每批 10 条、单任务顺序写入、批次间隔 0.2 秒。可通过环境变量调整：

```powershell
$env:LESSON3_BATCH_SIZE = "10"
$env:LESSON3_REQUEST_INTERVAL_SECONDS = "0.2"
$env:LESSON3_RETRY_ATTEMPTS = "3"
```

只对 429、超时、暂时网络故障和 5xx 类错误重试。认证、API key、collection schema 和向量维度错误会直接报错。

### 4. 检索与真实 Agent 回答

```powershell
.venv\Scripts\python.exe ..\high_lessons\lesson_03_rag_service\lesson.py --mode search --question "发动机抖动可能与什么故障码有关？"
.venv\Scripts\python.exe ..\high_lessons\lesson_03_rag_service\lesson.py --mode ask --question "P0302 的可能原因是什么？"
```

`search` 返回实际检索引用。`ask` 先检索；无命中时返回 `status: no_match`，不会调用模型。命中时使用 `RAGMiddleware(static)` 调用真实 Agent，再一起输出答案和实际引用。

### 5. 评估

```powershell
.venv\Scripts\python.exe ..\high_lessons\lesson_03_rag_service\lesson.py --mode evaluate --top-k 3
```

评估动态生成 20 条查询：前 18 条使用 Excel 中的真实 DTC code，另有 2 条无命中查询。输出包含每条 expected code、实际 code、是否通过和 `recall_at_k`。失败记录就是后续要分析的 bad case。

## 验收标准

| 类型 | 如何验收 |
|---|---|
| 正常 | `preflight` 读到 9,533 条；P0302 单条索引、检索和回答均返回可回查引用。 |
| 幂等 | 同一数据重复 `resume` 后，没有新的完成批次；Milvus 用稳定 ID 覆盖已有记录。 |
| 中断恢复 | 索引中断后再次 `resume`，只写未完成批次。 |
| 异常 | 缺配置、Excel 列错误、认证错误、维度错误和检查点身份变化都有可定位错误。 |
| 并发 | 两个独立 `search` 请求并发时，返回的 code 和引用不串扰。 |
| 评估 | 20 条查询输出 Recall@K 和失败记录。 |

## 本课边界

- 本课使用真实 Milvus、DashScope Embedding 和真实 Chat 模型。
- Redis 已作为运行环境健康检查；RedisMessageBus 的跨进程投递进入第 6 课。
- Docker 只承载 Milvus/Redis 等服务；Docker 镜像、应用健康检查和部署验收进入第 6 课。
- 第 4 课才接入 OpenTelemetry / Langfuse Trace。

## 已验证结果（2026-11-27）

- Docker 服务启动后，Milvus 和 Redis 连接恢复；本课只使用课程 collection `dtc_sae_lesson3_v1`。
- `preflight` 读取 Excel 9,533 条，目标 collection 初始不存在。
- 单条 `P0302` 的真实索引、检索和 Agent 回答通过；`hint_injected` 为 `true`，引用包含来源文件、Excel 行号和分数。
- 全量索引完成 954 批。运行中断后，检查点先跳过 142 批，完成其余 812 批；第二次 `resume` 跳过全部 954 批。
- Milvus 文档统计为 1 个来源文档、9,533 个 Chunk。
- 20 条真实检索评估全部通过；18 条带期望 DTC 的查询 Recall@3 为 1.00。`P0302` 与 `B001A` 的并发检索引用未串扰。
