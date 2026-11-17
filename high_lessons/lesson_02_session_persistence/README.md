# 高级第 2 课：Session 生命周期、并发隔离、SQLite 持久化

本课交付一个不依赖 Redis、MySQL 或真实模型的本地实验。它使用当前源码中的 `AsyncSQLAlchemyStorage` 写入 SQLite，使用 `InMemoryMessageBus.acquire_lock()` 控制同一 session 的并发访问。

## 运行

```powershell
cd C:\Users\Administrator\Desktop\L05_agentscope-learning
.\agentscope\.venv\Scripts\python.exe .\high_lessons\lesson_02_session_persistence\lesson.py
.\agentscope\.venv\Scripts\python.exe -m unittest discover -s .\high_lessons\lesson_02_session_persistence -p test_lesson.py -q
```

脚本会在本目录 `runtime/session_lesson.sqlite3` 创建演示数据库；测试使用临时目录，不污染该文件。

## 生命周期与边界

```text
请求 (user_id, agent_id, session_id)
  -> 使用三元组生成全局 record_id
  -> InMemoryMessageBus.acquire_lock(scope)
  -> SQLite 读取/创建 SessionRecord 与 AgentState
  -> 追加 UserMsg + 确定性 AssistantMsg
  -> update_session_state()
  -> 返回持久化文本快照
```

- 同一 `(user_id, agent_id, session_id)` 共用 lock，因此按到达顺序串行。
- 不同 scope 使用不同 lock，可并发执行；数据库记录也用三元组派生的 `record_id` 隔离。
- SQLite 可恢复 `AgentState.context` 等 Pydantic 可序列化数据。
- 进程内 `_runtime_sessions` 仅表示运行时对象。服务重启后会新建，不能通过 SQLite 重建。

## 当前源码依据

- `agentscope/src/agentscope/app/storage/_sql/_storage.py`：`AsyncSQLAlchemyStorage.upsert_session`、`update_session_state`、`get_session`。
- `agentscope/src/agentscope/app/message_bus/_in_memory_message_bus.py`：`InMemoryMessageBus.acquire_lock` 使用每 key 的 `asyncio.Lock`，只适用于单进程。
- `agentscope/src/agentscope/state/_state.py`：`AgentState.context` 是可保存的消息列表。

生产多进程部署需要替换为 Redis 等分布式锁/消息总线；本课不把本地 `asyncio.Lock` 表述为跨进程互斥。
