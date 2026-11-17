# 第 5 课：Mem0 长期记忆

## 目标

本课实现用户长期事实的写入、召回和 Context 注入。它不读取 SAE Excel，也不访问第 4 课的 Milvus collection。

课程使用当前 AgentScope 源码的 `Mem0Middleware`：`static_control` 模式会在回复前检索记忆、在 `ReplyStartEvent` 后将命中内容写入 Agent Context、在回复结束后写回本轮用户消息和最终回答。

## 与第 4 课的边界

| 内容 | 第 4 课 RAG | 第 5 课长期记忆 |
|---|---|---|
| 数据主体 | SAE 外部领域知识 | 单个用户的持久事实与偏好 |
| 主键/隔离 | DTC `code` | `user_id` + `agent_id` |
| 写入时机 | 显式索引 Excel | 每轮回复完成后自动写回 |
| 注入时机 | 每次查询的检索 Hint | 仅召回与当前问题相关的用户记忆 |
| 删除语义 | 重建或删除知识源记录 | 后续课程验证更新、遗忘和删除 |

## 代码流程

```text
用户问题 + user_id
        |
        v
Mem0Middleware.on_reply()
        |
        +--> Mem0 search(filters={user_id, agent_id})
        |         |
        |         v
        |   命中记忆作为 Hint 注入 Agent Context
        |
        v
DeepSeek Agent 生成最终回复
        |
        v
Mem0 add(本轮 user + assistant 消息)
        |
        v
课程目录 .mem0/qdrant + .mem0/history.db
```

## 存储与隔离策略

- `MEM0_DIR` 在导入 Mem0 前固定为本课 `.mem0/`，不写入用户目录 `~/.mem0`。
- Qdrant local collection 默认为 `lesson5_user_memory_v1`，向量维度取 DashScope 实际配置的 `1024`。
- 每次检索过滤 `user_id` 和固定 `agent_id=lesson5-memory-agent`。不同用户不能互相召回记忆。
- 本课使用 `await_write=True`：写回失败会作为本轮错误暴露，不把失败藏在后台日志中。
- `.mem0/` 是运行数据，不应提交 Git；删除该目录会清除本课长期记忆。

## 运行方式

从 `agentscope/` 目录执行：

```powershell
.venv/Scripts/python.exe ../basic_lessons/lesson_05_long_term_memory/lesson.py --mode preflight --user-id student-a

# 第一轮：写入一个可长期保留的偏好
.venv/Scripts/python.exe ../basic_lessons/lesson_05_long_term_memory/lesson.py --mode ask --user-id student-a --question "请记住：我的车辆是 2018 Honda Civic，我偏好先做低成本排查。"

# 第二轮：新的 Agent 实例仍可为同一 user_id 召回第一轮信息
.venv/Scripts/python.exe ../basic_lessons/lesson_05_long_term_memory/lesson.py --mode ask --user-id student-a --question "我的车辆和排查偏好是什么？"

# 隔离验证：不得召回 student-a 的信息
.venv/Scripts/python.exe ../basic_lessons/lesson_05_long_term_memory/lesson.py --mode ask --user-id student-b --question "我的车辆和排查偏好是什么？"
```

依赖已安装到 `agentscope/.venv`：`mem0ai>=2.0.0`。真实运行还需要根目录 `.env` 中的 `LLM_*` 与 `DASHSCOPE_*` 配置；密钥不得写入课程代码、README 或测试。

## 验收标准

| 类型 | 验收点 |
|---|---|
| 正常 | 第一轮事实写入后，第二轮同一 `user_id` 的回答中 `memory_injected=true`，并准确引用已写入的车辆或偏好。 |
| 异常 | 空 `user_id`、空问题和缺失模型配置给出可定位错误；不创建跨用户共享的记忆。 |
| 并发 | `student-a` 与 `student-b` 并发提问时，检索过滤始终保留各自 `user_id`，Context 不串扰。 |
| 持久化 | 重启 CLI 后，同一 `user_id` 仍能从 `.mem0/qdrant` 召回记忆。 |
| 边界 | DTC、SAE 描述等公共知识不得写入用户长期记忆；继续使用第 4 课 RAG。 |

## 验证命令

```powershell
.venv/Scripts/python.exe -m unittest discover -s ../basic_lessons/lesson_05_long_term_memory -p test_lesson.py -q
.venv/Scripts/python.exe -m unittest discover -s tests -p mem0_middleware_test.py -q
```

第一条覆盖课程的正常调用契约、空用户异常和并发用户隔离。第二条运行当前 AgentScope 源码的 `Mem0Middleware` 测试，覆盖静态检索/注入/写回、写入与查询失败、`user_id`/`agent_id` 过滤、工具模式和并发场景。真实端到端验收使用上方三条 `ask` 命令，不用 mock 替代。

## 已验证结果（2026-11-12）

- `student-a` 第一轮写入车辆与偏好，检索结果为 0 条、`memory_injected=false`，写回成功。
- 新 CLI 进程以同一 `student-a` 提问，检索到 2 条记忆、`memory_injected=true`，回答正确引用了 2018 Honda Civic 与低成本优先偏好。
- `student-b` 执行同一查询时检索到 0 条、`memory_injected=false`，没有出现 `student-a` 的信息。
- `test_lesson.py` 共 6 项通过；安装 `apscheduler 3.11.3` 后，AgentScope 源码的 `mem0_middleware_test.py` 共 31 项通过。
- Mem0 输出 spaCy 与 fastembed 缺失提示；它们只影响词形/关键词扩展检索，不影响本课已经验证的 DashScope 稠密向量检索和隔离行为。

## 关键源码依据

- `agentscope/src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py::Mem0Middleware.on_reply`：检索、注入和写回顺序。
- 同文件 `Mem0Middleware._async_search`：检索过滤使用 `user_id` 与可选 `agent_id`。
- 同文件 `Mem0Middleware._resolve_client`：以 AgentScope Chat/Embedding model 构造 Mem0 `AsyncMemory`。
- `agentscope/tests/mem0_middleware_test.py`：当前版本的正常、异常、隔离和并发行为测试。

## 边界

- `Mem0Middleware` 负责记忆提取与召回，不替代业务知识库、会话持久化或 Workspace。
- 本课只使用 `static_control`，以固定检索和自动写回建立可验证链路。`agent_control` 和 `both` 的记忆工具作为源码测试覆盖项，后续再单独比较。
- 记忆更新与删除需要依赖 Mem0 的 memory ID；本课先验证真实生命周期中的写入、召回与隔离，不把删除 API 与 RAG、Workspace 混在同一节课。
