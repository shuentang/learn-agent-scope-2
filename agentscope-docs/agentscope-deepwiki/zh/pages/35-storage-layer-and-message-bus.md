# 存储层与消息总线

## 目的与范围

存储层与消息总线为 AgentScope 2.0 多租户服务架构提供持久化与实时传输基础设施 [src/agentscope/app/message_bus/_base.py:4-9]()、[src/agentscope/app/storage/_base.py:29-30]()。**存储层**通过 `StorageBase` 实现（`RedisStorage` 和 `AsyncSQLAlchemyStorage`）管理智能体、会话、凭据、工具和对话历史的长期状态持久化 [src/agentscope/app/storage/_base.py:29-30]()、[src/agentscope/app/storage/_redis_storage.py:56-57]()、[src/agentscope/app/storage/_sql/_storage.py:95-109]()。**消息总线**（`MessageBus`、`RedisMessageBus`、`InMemoryMessageBus`）充当支持事务、可推送的传输层，用于实时事件流、基于队列的智能体收件箱和分布式同步 [src/agentscope/app/message_bus/_base.py:53-59]()、[src/agentscope/app/message_bus/_redis_message_bus.py:48-71]()、[src/agentscope/app/message_bus/_in_memory_message_bus.py:30-56]()。

来源：[src/agentscope/app/message_bus/_base.py:4-9]()、[src/agentscope/app/storage/_base.py:29-30]()、[src/agentscope/app/message_bus/_in_memory_message_bus.py:30-56]()

---

## 存储层架构

存储子系统将持久化操作抽象在 `StorageBase` 抽象基类之后 [src/agentscope/app/storage/_base.py:32-33]()。该接口定义了统一的异步契约，用于管理用户作用域实体、配置记录和关系层级 [src/agentscope/app/storage/_base.py:51-279]()。

### StorageBase 接口
`StorageBase` 定义了跨多个资源域的生命周期管理方法：
- **凭据**：`upsert_credential()`、`list_credentials()`、`get_credential()` 和 `delete_credential()` [src/agentscope/app/storage/_base.py:51-116]()。
- **MCP 客户端**：`upsert_mcp()`、`list_mcps()`、`get_mcp()`、`get_mcp_by_name()` 和 `delete_mcp()` [src/agentscope/app/storage/_base.py:119-204]()。
- **Skill**：`upsert_skill()`、`list_skills()`、`get_skill()`、`get_skill_by_name()` 和 `delete_skill()` [src/agentscope/app/storage/_base.py:207-279]()。
- **智能体与会话**：`upsert_agent()`、`list_agents()`、`get_agent()`、`delete_agent()`、`upsert_session()`、`list_sessions()`、`get_session()` 和 `delete_session()` [src/agentscope/app/storage/_base.py:51-279]()。

来源：[src/agentscope/app/storage/_base.py:32-279]()

---

### 具体后端

#### RedisStorage
`RedisStorage` 使用 `redis.asyncio` 实现 `StorageBase`，并利用 `RedisStorage.KeyConfig` 中定义的结构化键模板 [src/agentscope/app/storage/_redis_storage.py:56-138]()。
- **滑动 TTL**：支持可选的 `key_ttl` 参数，在每次写操作时刷新键的过期时间 [src/agentscope/app/storage/_redis_storage.py:152-176]()。
- **敏感信息清理**：使用 `_dump_with_secrets()` 确保敏感参数被安全序列化 [src/agentscope/app/storage/_redis_storage.py:30-32]()。
- **唯一性索引**：使用 Redis 哈希（`mcp_name_index`、`skill_name_index`）对工具和 Skill 名称实施按用户唯一的约束 [src/agentscope/app/storage/_redis_storage.py:82-86]()。

#### AsyncSQLAlchemyStorage
`AsyncSQLAlchemyStorage` 提供关系型后端，使用 SQLAlchemy 2.0 异步引擎（`AsyncEngine`、`AsyncSession`）[src/agentscope/app/storage/_sql/_storage.py:95-109]()。
- **朴素 UTC 时间戳**：使用 `_utcnow()` 和 `_to_naive_utc()` 规范化所有日期时间，确保分布式部署中的跨节点可比性 [src/agentscope/app/storage/_sql/_storage.py:72-92]()。
- **方言可移植性**：使用方言中立的结构，支持 SQLite（`sqlite+aiosqlite`）、PostgreSQL（`postgresql+asyncpg`）和 MySQL [src/agentscope/app/storage/_sql/_storage.py:3-9]()。
- **模式管理**：通过 `Base.metadata.create_all` 支持 `create_tables`，并通过 `auto_migrate` 在启动时执行 Alembic 升级脚本 [src/agentscope/app/storage/_sql/_storage.py:111-142]()。

来源：[src/agentscope/app/storage/_redis_storage.py:30-138]()、[src/agentscope/app/storage/_sql/_storage.py:72-160]()

---

## 关系模式、Alembic 与记录模型

`AsyncSQLAlchemyStorage` 中的关系后端将领域记录映射到 `src/agentscope/app/storage/_sql/_tables.py` 中定义的规范化 SQL 表。实体在持久化前被包装为 Pydantic 记录模型，将元数据（例如所有者 `user_id` 和时间戳）绑定到核心领域数据结构 [tests/storage_redis_test.py:42-53]()。

### 核心数据库表与记录模型
- `AgentRow` / `AgentRecord`：存储智能体定义、系统提示词和配置 blob（`AgentData`）[src/agentscope/app/storage/_sql/_tables.py:43-58]()、[tests/storage_redis_test.py:51-62]()。
- `SessionRow` / `SessionRecord`：维护会话状态、工作区绑定、`SessionOrigin`（`UserOrigin`、`ScheduleOrigin`、`ChannelOrigin`、`TeamOrigin`、`SOPOrigin`）以及关联的智能体引用 [src/agentscope/app/storage/_sql/_tables.py:43-58]()、[src/agentscope/app/storage/_model/_session.py:15-108]()。
- `MessageRow`：持久化与特定会话关联的顺序消息历史 [src/agentscope/app/storage/_sql/_tables.py:43-58]()。
- `CredentialRow` / `CredentialRecord`：存储每个用户的提供方认证负载 [src/agentscope/app/storage/_sql/_tables.py:43-58]()、[src/agentscope/app/storage/_model/__init__.py:12-12]()。
- `ScheduleRow` & `TeamRow`：管理循环任务定义与多智能体团队名册（`TeamData`）[src/agentscope/app/storage/_sql/_tables.py:43-58]()、[src/agentscope/app/storage/_model/__init__.py:54-54]()。

### 映射器与序列化契约
Pydantic 记录模型与 SQLAlchemy ORM 行之间的转换由 `src/agentscope/app/storage/_sql/_mappers.py` 中的 `_from_record()` 和 `_to_record()` 处理 [src/agentscope/app/storage/_sql/_mappers.py:54-137]()。信封字段（`id`、`created_at`、`updated_at`）和带索引的搜索属性被提升为专用列，其余属性以 JSON 形式存储在 `payload` 列中。

标题：存储实体映射
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        User["UserIdentity"]
        AgentDef["AgentDefinition"]
        ChatSess["ChatSession"]
        History["MessageHistory"]
        TeamDef["AgentTeam"]
        KBDef["KnowledgeBase"]
    end

    subgraph "CodeEntitySpace"
        UserID["user_id"]
        ARec["AgentRecord"]
        SRec["SessionRecord"]
        MsgList["List[Msg]"]
        TRec["TeamRecord"]
        KRec["KnowledgeBaseRecord"]
        SQLStorage["AsyncSQLAlchemyStorage"]
        MapperFrom["_from_record"]
        MapperTo["_to_record"]
    end

    User --> UserID
    AgentDef --> ARec
    ChatSess --> SRec
    History --> MsgList
    TeamDef --> TRec
    KBDef --> KRec

    ARec --> MapperFrom
    MapperFrom -->|"AgentRow"| SQLStorage
    SRec --> MapperFrom
    MapperFrom -->|"SessionRow"| SQLStorage

    SQLStorage -->|"MessageRow"| MsgList
    SQLStorage -->|"TeamRow"| TRec
    SQLStorage -->|"KnowledgeBaseRow"| KRec
```
来源：[src/agentscope/app/storage/_sql/_tables.py:43-58]()、[src/agentscope/app/storage/_sql/_mappers.py:54-137]()、[tests/storage_redis_test.py:42-62]()

---

## Redis 键配置与命名空间

`RedisStorage` 通过 `RedisStorage.KeyConfig` 中的嵌套模板组织多租户键 [src/agentscope/app/storage/_redis_storage.py:59-151]()。

| 实体 | 键模板 | Redis 数据结构 |
|:---|:---|:---|
| **智能体** | `agentscope:user:{user_id}:agent:{agent_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:71-71]() |
| **会话** | `agentscope:user:{user_id}:session:{session_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:72-72]() |
| **消息** | `agentscope:user:{user_id}:session:{session_id}:messages` | 列表 [src/agentscope/app/storage/_redis_storage.py:97-99]() |
| **凭据** | `agentscope:user:{user_id}:credential:{credential_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:68-70]() |
| **团队** | `agentscope:user:{user_id}:team:{team_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:130-131]() |
| **调度** | `agentscope:user:{user_id}:schedule:{schedule_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:104-104]() |
| **知识库** | `agentscope:user:{user_id}:knowledge_base:{knowledge_base_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:133-136]() |

来源：[src/agentscope/app/storage/_redis_storage.py:59-151]()

---

## 消息总线抽象与消费模式

`MessageBus` 抽象基类提供实时消息传输层 [src/agentscope/app/message_bus/_base.py:53-59]()。它与 `StorageBase` 解耦，从而可以在关系数据库上持久化，同时利用高吞吐量的推送代理实现实时投递 [src/agentscope/app/message_bus/_base.py:4-9]()。

该接口提供正交的消费模式，通过 `MessageBusKeys` 中的辅助定义进行管理 [src/agentscope/app/message_bus/_base.py:53-475]()、[src/agentscope/app/message_bus/_keys.py:19-24]()：
1. **模式 A（排空队列）**（`queue_push()`、`queue_drain()`、`queue_delete()`）：带滑动 TTL 的读取即确认队列，用于智能体收件箱 [src/agentscope/app/message_bus/_base.py:96-169]()。
2. **模式 C（重放日志）**（`log_append()`、`log_read()`、`log_trim()`）：仅追加日志，支持基于游标的读取，用于 SSE 事件历史 [src/agentscope/app/message_bus/_base.py:176-240]()。
3. **模式 D（瞬态广播）**（`publish()`、`subscribe()`）：用于唤醒信号的即发即忘发布/订阅通道 [src/agentscope/app/message_bus/_base.py:273-308]()。
4. **模式 E（分布式锁）**（`acquire_lock()`、`is_locked()`、`try_lock()`、`unlock()`）：用于会话并发控制的互斥原语 [src/agentscope/app/message_bus/_base.py:358-401]()。
5. **模式 F（注册表映射）**（`registry_set()`、`registry_set_if()`、`registry_pop()`）：支持比较并设置语义的哈希映射，用于跟踪活动任务 [src/agentscope/app/message_bus/_base.py:411-475]()。

来源：[src/agentscope/app/message_bus/_base.py:53-475]()、[src/agentscope/app/message_bus/_keys.py:19-24]()

---

## 消息总线具体后端与 Lua 脚本

### RedisMessageBus
`RedisMessageBus` 基于 Redis 原语实现 `MessageBus` 协议 [src/agentscope/app/message_bus/_redis_message_bus.py:48-71]()。
- **队列与日志操作**：结合 Redis Streams 与 `_QUEUE_DRAIN_LUA` 等原子 Lua 脚本，以保证单消费者投递 [src/agentscope/app/message_bus/_redis_message_bus.py:21-27]()。
- **注册表与锁定**：使用 Redis 哈希配合自定义 Lua 脚本（`_REGISTRY_SET_IF_LUA`、`_REGISTRY_POP_LUA`），实现安全的条件更新与取一次（take-once）语义 [src/agentscope/app/message_bus/_redis_message_bus.py:32-45]()。

### InMemoryMessageBus
`InMemoryMessageBus` 提供纯 Python、由 `asyncio` 支持的 `MessageBus` 实现，专为单进程开发、测试和无外部依赖的降级场景设计 [src/agentscope/app/message_bus/_in_memory_message_bus.py:4-16]()。它将各模式映射到内部列表、字典以及 `asyncio.Queue`/`asyncio.Lock` 原语 [src/agentscope/app/message_bus/_in_memory_message_bus.py:30-56]()。

标题：消息总线数据流
```mermaid
sequenceDiagram
    participant CS as "ChatService"
    participant BUS as "RedisMessageBus"
    participant REDIS as "Redis"
    participant SUB as "SSESubscriber"

    CS->>BUS: "acquire_lock(session_id)"
    BUS->>REDIS: "SET lock:session:{sid} NX EX 600"
    REDIS-->>BUS: "OK"
    
    CS->>BUS: "log_append(session_id, event)"
    par Replay Log Mode C
        BUS->>REDIS: "XADD stream:replay:{sid} MAXLEN 1000"
    and Live Stream Mode D
        BUS->>REDIS: "PUBLISH stream:live:{sid} event"
    end
    REDIS-->>SUB: "Event delivered via Pub/Sub"
    
    CS->>BUS: "exit context"
    BUS->>REDIS: "DEL lock:session:{sid}"
```

标题：协调与分发架构
```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        AgentWakeup["AgentWakeupRequest"]
        SessionCancel["SessionCancellation"]
        ChannelLife["ChannelHeartbeat"]
    end

    subgraph "CodeEntitySpace"
        WUP["MessageBusKeys.session_events()"]
        CAN["MessageBusKeys.session_lock()"]
        LIFE["MessageBusKeys.projection_namespace()"]
        WD["WakeupDispatcher"]
        CD["CancelDispatcher"]
        CLD["ChannelLifecycleDispatcher"]
        CRR["ChatRunRegistry"]
        RMB["RedisMessageBus"]
        IMB["InMemoryMessageBus"]
    end

    AgentWakeup --> WUP
    SessionCancel --> CAN
    ChannelLife --> LIFE

    WUP -->|"subscribe"| WD
    CAN -->|"acquire"| CD
    LIFE -->|"project"| CLD

    WD -->|"ChatService.run()"| CRR
    CD -->|"task.cancel()"| CRR
    CLD -->|"reconcile()"| CRR

    RMB --> WUP
    IMB --> WUP
```
来源：[src/agentscope/app/message_bus/_redis_message_bus.py:21-71]()、[src/agentscope/app/message_bus/_keys.py:67-149]()、[src/agentscope/app/message_bus/_in_memory_message_bus.py:30-88]()

---
