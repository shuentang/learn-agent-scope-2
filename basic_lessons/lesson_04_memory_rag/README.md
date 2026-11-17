# 第 4 课：RAG 检索注入

## 当前状态

实验代码位于 `lesson.py` 与 `lesson_app/`。`preflight` 已通过 Excel 读取验证；单条 `P0302` 的真实检索与 Context 注入链路已通过。本轮验证使用 `.env` 中的 DashScope Embedding；本地 BGE-M3 保留为后续替换实验。

离线测试已补齐：`test_lesson.py` 13 项通过（2026-11-17），覆盖 DTC 提取、Excel 结构校验、`metadata.code` 精确过滤、static 模式阈值、Hint 事件收集、无最终 Msg 与并发隔离。全量 9,533 行索引、断点续跑和检索评估归高级第 3 课。

## 目标

使用 SAE Excel 数据建立本地 RAG：读取数据、生成 BGE-M3 向量、写入 Milvus、检索匹配的故障码记录，并将带来源信息的检索结果注入 AgentScope Agent 的 Context，完成真实端到端回答。

本课将核验 `ReMeMiddleware` 与 `Mem0Middleware` 的当前 API 和适用范围，但不把它们作为 SAE 知识库的并行实现。

## 已核验的环境事实

- 数据源：`C:/Users/Administrator/Desktop/D01SAE数据/SAE的衍生品/OBDex-main/data/generic/sae_yaml_export.xlsx`
- Sheet：`codes`；数据行数：9,533；列数：21。
- `code` 列无空值、无重复，可作为来源记录的稳定业务键。
- Milvus：从根目录 `.env` 读取 `MILVUS_URI`、`MILVUS_TOKEN`；2026-11-12 已完成只读连接检查，collection 列表为空。
- 本课 collection：`dtc_sae_lesson4_v1`。课程只创建和使用这个 collection，不删除或覆盖其他 collection。
- Embedding 模型目录：`D:/model/bge-m3`。
- 硬件：NVIDIA GeForce RTX 3060，8 GiB 显存。
- 当前课程虚拟环境缺少 `sentence-transformers`、`torch`、`mem0` 和 `reme`。这些依赖不阻塞本轮 DashScope Embedding 验证；本地 BGE-M3 实验前需要安装并固定版本。

`.env`、token、模型密钥和完整连接字符串不得写入日志、README、测试快照或 Git。

## 数据与检索契约

每条 SAE 记录生成一条可追溯的知识单元：

- 业务 ID：`code`。
- 向量文本：以 `code`、`title`、`description` 为基础；维修相关字段是否加入由实现时对缺失率和检索效果验证后决定。
- metadata：至少包含 `code`、`brand`、`source_file`、`category` 和来源行标识。metadata 用于结果展示、精确过滤和溯源，不能替代向量文本。
- 维度：由实际加载的 BGE-M3 模型输出决定。创建 collection 前必须校验写入向量维度与 collection schema 一致。
- 索引策略：同一来源记录重复导入必须幂等，不得产生重复向量。
- 查询限制：问题含标准 DTC code（如 `P0302`、`C0022`）时，以 Milvus `metadata.code` 精确过滤作为必经条件，再在该子集内排序；此路径不再用相似度阈值淘汰结果。没有 DTC code 时，使用向量相似度并过滤低于 `0.65` 的结果。

## 代码流程

```text
sae_yaml_export.xlsx / codes sheet
            |
            v
数据校验：列名、空 code、重复 code、文本字段
            |
            v
记录标准化：text + metadata + source row
            |
            v
DashScope Embedding -> Embedding 向量
            |
            v
Milvus / dtc_sae_lesson4_v1
            |
            v
AgentScope KnowledgeBase.search()
            |
            v
RAGMiddleware（static 模式）注入带 code 和来源的检索片段
            |
            v
真实 Chat Model -> 最终回答 + 引用的 SAE code
```

`RAGMiddleware` 的 static 模式用于本课的确定性验收：每个用户问题都触发检索并临时注入结果。agentic 模式会把检索暴露为 Tool，由模型自行决定是否调用；它作为对比实验，不作为本课主验收路径。

## AgentScope 调用边界

- `agentscope.rag.KnowledgeBase` 绑定 Embedding model、VectorStore 与 collection；它负责检索、插入和 metadata scope。
- `agentscope.middleware.RAGMiddleware` 负责将知识库检索结果以 Hint 注入 Agent Context。
- 当前源码的 `MilvusLiteStore` 可接收 Milvus-compatible URI，但课程实现必须先以本地 Milvus server 完成连接、schema、写入和检索验证；不能把 Milvus Lite 本地文件行为当作 server 行为。
- ReMe、Mem0 保存用户偏好或对话事实；SAE Excel 是外部领域知识。两类数据的写入策略、生命周期和删除语义不同，不能混用。
- Session 持久化、跨进程并发和 Workspace 沙箱不属于本课。

## 运行方式

从 `agentscope/` 目录使用项目虚拟环境运行：

```powershell
.venv/Scripts/python.exe ../basic_lessons/lesson_04_memory_rag/lesson.py --mode preflight
.venv/Scripts/python.exe ../basic_lessons/lesson_04_memory_rag/lesson.py --mode index
.venv/Scripts/python.exe ../basic_lessons/lesson_04_memory_rag/lesson.py --mode index --code P0302
.venv/Scripts/python.exe ../basic_lessons/lesson_04_memory_rag/lesson.py --mode ask --question "P0302 的可能原因是什么？"
.venv/Scripts/python.exe -m unittest discover -s ../basic_lessons/lesson_04_memory_rag -p test_lesson.py -q
```

`preflight` 校验 Excel 结构；`index` 创建或幂等更新本课 collection；`ask` 执行真实检索、Context 注入和 Agent 回答。本轮使用 DashScope Embedding；切换本地 BGE-M3 前再安装 GPU 推理依赖。

`--code` 用于教学阶段只索引 Excel 中指定的真实记录，验证导入、检索和注入链路；不替代全量索引验收。

`RAGMiddleware` 的 static 模式会把查询改写为带 `user:` 前缀的检索文本。因此，标准 DTC code 的精确过滤路径不能再叠加通用相似度阈值；否则同一条记录会因改写后的相似度分数下降而在注入阶段被错误排除。

## 验收标准

| 类型 | 验收点 |
|---|---|
| 正常 | 读取 `codes` 的 9,533 条记录；写入后按 `code`、`title` 或 `description` 查询，Top-K 返回 Excel 中可核对的记录。 |
| 正常 | Agent 最终回答包含检索到的 `code` 和相应来源字段；回答内容能回查至 Excel。 |
| 异常 | 缺少 Milvus 配置、模型目录、必填列、空查询或不匹配向量维度时，命令给出可定位错误，不创建半完成 collection。 |
| 异常 | 无检索命中时，Agent 明确说明无匹配知识，不伪造故障码或维修结论。 |
| 并发 | 两个不同查询并发检索时，结果、metadata 与注入 Context 不串扰。 |
| 幂等 | 对相同 Excel 再次执行索引，不增加重复向量；记录数与来源数据一致。 |

课程验收使用 Excel 中的记录和查询构造，不用 mock 数据替代数据质量、向量检索或最终回答验证。

## 已验证结果（2026-11-17）

- `preflight`：`sae_yaml_export.xlsx` 的 `codes` sheet 9,533 行、21 列，`code` 无空值、无重复。
- 真实链路：`--mode index --code P0302` 与 `--mode ask` 的 `P0302` 查询通过，回答包含检索到的 `code`。
- 离线：13 项测试通过，使用内存工作簿、Embedding/KnowledgeBase 替身与脚本化 Agent，不连网络。

## 已知问题

- `lesson_app/service.py:41` 的 `range(0, len(chunks), 10)` 与 `chunks[start : start + 100]` 不一致，全量索引可能重复写入；进入高级第 3 课前必须核验并修正。

## 重点与边界

- RAG 是外部知识检索链路，重点是可追溯性、检索质量和 Context 注入。
- 长期记忆是用户或 Agent 的长期状态，重点是写入筛选、召回、更新和遗忘策略。
- Embedding 负责相似度表示，不保证最终回答正确；必须保留 `code` 和来源 metadata。
- Milvus 负责向量索引与查询，不负责决定文本拼接、切分规则或回答事实。
- Docker 只提供已部署的 Milvus 运行环境；本课不学习 Workspace、容器生命周期或 K8s。
