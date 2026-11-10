# 会话管理与聊天执行

## 目的与范围

在 AgentScope 2.0 中，会话管理与聊天执行为多租户、生产级智能体服务提供稳健的后端基础设施 [src/agentscope/app/_service/_chat.py:2-13]()。该子系统通过分布式锁保证每个会话的智能体执行串行化 [src/agentscope/app/_service/_chat.py:146-153]()，提供可靠的事件广播与持久重放日志 [src/agentscope/app/_service/_chat.py:9-13]()，并支持由后台完成、工具事件或调度触发器触发的空闲会话异步恢复。

**范围**：本页涵盖 `ChatService` [src/agentscope/app/_service/_chat.py:140-153]()、`ChatRunRegistry` [src/agentscope/app/_lifespan.py:84-89]()、唤醒与取消分发器、`BackgroundTaskManager` [src/agentscope/app/_lifespan.py:79-82]()、中间件栈（`InboxMiddleware`、`StateChangeMiddleware`、`ToolOffloadMiddleware`、`SOPStepSubmitMiddleware`、`TeamMemberLoopMiddleware`、`RAGMiddleware`、`TTSMiddleware`）[src/agentscope/app/_service/_chat.py:45-52]()、收件箱交接协议 [src/agentscope/app/_bus_ops.py:23-30]()、RAG 与 TTS 集成，以及底层的会话与工作区服务 [src/agentscope/app/_service/_session.py:98-140]()。

来源：[src/agentscope/app/_service/_chat.py:2-153]()、[src/agentscope/app/_lifespan.py:79-89]()、[src/agentscope/app/_service/_session.py:98-140]()

---

## 聊天执行架构（`ChatService`）

`ChatService` 是让智能体针对特定会话执行的单一事实来源 [src/agentscope/app/_service/_chat.py:2-7]()。HTTP REST 聊天端点和异步唤醒分发器都会经由 `ChatService.run` 路由，确保一致的校验、中间件装配和状态持久化 [src/agentscope/app/_service/_chat.py:140-148]()。

### `ChatService.run` 工作流程

1.  **分布式会话锁定**：`ChatService` 将执行包装在 `MessageBus.session_run` 中，该方法获取会话键上的分布式锁 [src/agentscope/app/_service/_chat.py:146-153]()。这保证在所有集群副本中，每个会话最多只有一个活动执行。
2.  **资源解析**：它通过 `ResourceAccessService` 解析智能体记录，使用 `WorkspaceManagerBase` 构建或挂载会话的隔离工作区，并初始化模型与工具包配置 [src/agentscope/app/_service/_chat.py:155-195]()。
3.  **消息输入处理**：用户输入或续接提示词会被摄取并通过 `StorageBase` 持久化。如果作为没有新输入的唤醒触发器运行，它会使用收件箱交接机制消费会话消息收件箱中的待处理条目。
4.  **智能体回复流**：它调用 `agent.reply_stream()`，同时通过会话事件发布原语将每个产生的 `AgentEvent` 扇出到实时发布/订阅通道和持久重放日志。
5.  **状态同步**：完成后，更新后的 `AgentState` 和最终消息会被提交回 `StorageBase` [src/agentscope/app/_service/_chat.py:2-7]()。

### 代码到概念桥接：聊天执行

```mermaid
graph TD
    subgraph CodeEntitySpace
        CS["ChatService.run"]
        MB["MessageBus.session_run"]
        AS["StorageBase"]
        WM["WorkspaceManagerBase"]
        AG["Agent.reply_stream"]
        PSE["publish_session_event"]
    end

    subgraph NaturalLanguageSpace
        Lock[""Distributed Session Lock""]
        Persistence[""Durable State & Message Storage""]
        SandboxedSpace[""Per-Session Workspace Isolation""]
        Stream[""Live Event Streaming & Replay Log""]
    end

    CS -->|"acquires"| MB
    MB -->|"implements"| Lock
    CS -->|"persists to"| AS
    AS -->|"manages"| Persistence
    CS -->|"allocates via"| WM
    WM -->|"provides"| SandboxedSpace
    CS -->|"drives"| AG
    AG -->|"emits events to"| PSE
    PSE -->|"publishes to"| Stream
```
*图：ChatService 代码到概念映射*

来源：[src/agentscope/app/_service/_chat.py:2-195]()、[src/agentscope/app/_bus_ops.py:23-30]()

---

## 生命周期、并发与分发器

AgentScope 使用集成到 FastAPI 应用生命周期中的专用注册表和分发器，跨 Worker 节点协调分布式后台工作 [src/agentscope/app/_lifespan.py:37-103]()。

### 关键组件

-   **`ChatRunRegistry`**：一个进程内注册表，跟踪所有进行中的聊天运行 `asyncio.Task` 实例 [src/agentscope/app/_lifespan.py:84-89]()。它使优雅关闭流程和取消分发器能够精确地定位活动任务。
-   **分发器（`WakeupDispatcher`、`CancelDispatcher`）**：通过 `MessageBus` 订阅唤醒与取消信号 [src/agentscope/app/_lifespan.py:14-14]()。当后台任务完成或计划任务触发时，唤醒分发器会触发 `ChatService.run`，以处理空闲或休眠会话的待处理收件箱条目。运行触发器通过 `MessageBusKeys` 进行类型标注。
-   **`BackgroundTaskManager`**：管理从主智能体循环中卸载的长时间运行工具执行 [src/agentscope/app/_lifespan.py:79-82]()。它使用元数据（`session_id`、`agent_id`、`user_id`）注册运行中的任务，以便工具取消或超时监控可以异步运行。

### 代码到概念桥接：并发与分发器

```mermaid
graph TD
    subgraph CodeEntitySpace
        WD["WakeupDispatcher"]
        CRR["ChatRunRegistry"]
        BTM["BackgroundTaskManager"]
        MB["MessageBus"]
    end

    subgraph NaturalLanguageSpace
        Wakeup[""Idle Session Wakeup & Inbox Drain""]
        TaskTrack[""Process-Level Asyncio Task Registry""]
        BgExec[""Long-Running Tool Offloading""]
    end

    WD -->|"subscribes via"| MB
    WD -->|"triggers"| Wakeup
    CRR -->|"records"| TaskTrack
    BTM -->|"manages"| BgExec
```
*图：并发与分发器映射*

来源：[src/agentscope/app/_lifespan.py:14]()、[src/agentscope/app/_lifespan.py:79-89]()

---

## 中间件集成流水线

`ChatService` 使用一套完整的中间件栈装配智能体，在关键生命周期钩子处拦截执行 [src/agentscope/app/_service/_chat.py:45-52]()。

### 中间件角色与钩子

| 中间件 | 目标钩子 | 描述 |
| :--- | :--- | :--- |
| `InboxMiddleware` | `on_reasoning` | 排空会话的 `MessageBus` 收件箱队列，并将待处理提示（例如工具完成结果或团队消息）作为 `HintBlock` 实例注入智能体上下文 [src/agentscope/app/_service/_chat.py:46]()。 |
| `StateChangeMiddleware` | `on_reply`、`on_acting` | 监控对任务列表、子智能体结构或权限上下文的修改，并向 UI 客户端发出 `CustomEvent` 通知 [src/agentscope/app/_service/_chat.py:48]()。 |
| `ToolOffloadMiddleware` | `on_acting` | 拦截工具执行；如果工具超过时间限制，则将调用卸载到 `BackgroundTaskManager`，产生一个合成的运行中响应，并在完成时安排异步唤醒 [src/agentscope/app/_service/_chat.py:49]()。 |
| `SOPStepSubmitMiddleware` | `on_acting` | 处理 SOP 步骤提交状态并触发阶段推进。 |
| `TeamMemberLoopMiddleware` | `on_reasoning` | 协调 Leader 与 Worker 智能体的团队交互循环 [src/agentscope/app/_service/_chat.py:50]()。 |
| `RAGMiddleware` | `on_reasoning` | 将知识库搜索结果作为静态提示注入，或向智能体工具包提供动态检索工具 [src/agentscope/app/_service/_chat.py:52]()。 |
| `TTSMiddleware` | `on_reply` | 将文本转语音合成集成到智能体回复流中，为助手消息附加音频块 [src/agentscope/app/_service/_chat.py:52]()。 |

### 收件箱交接协议

生产者与正在运行的智能体轮次通过 `_bus_ops.py` 中的辅助函数协调收件箱条目：
-   `deliver_to_inbox`：将负载推送到每会话收件箱队列，并在当前没有 Worker 注册为消费该会话时，将唤醒信号入队 [src/agentscope/app/_bus_ops.py:23-30]()。
-   `register_inbox_consumer` / `abandon_inbox_consumer` / `has_pending_inbox_or_release`：确保即将结束的运行在释放其消费者状态之前最后一次检查收件箱，防止负载恰好在运行完成时到达的竞态条件 [src/agentscope/app/_bus_ops.py:23-30]()。

### 数据流：后台工具完成与智能体唤醒

```mermaid
sequenceDiagram
    participant BT as BackgroundTaskManager
    participant MB as MessageBus
    participant WD as WakeupDispatcher
    participant CS as ChatService
    participant IM as InboxMiddleware
    participant AG as Agent

    Note over BT: "Long-Running Tool Finishes"
    BT->>MB: "Deliver Result to Session Inbox (deliver_to_inbox)"
    MB->>WD: "Enqueue Wakeup Signal (enqueue_run_trigger)"
    WD->>CS: "run(session_id, input=None)"
    CS->>IM: "on_reasoning() hook"
    IM->>MB: "Drain Inbox (has_pending_inbox_or_release)"
    IM-->>AG: "Inject HintBlock (Tool Result)"
    AG->>AG: "Resume ReAct Loop with Result"
```
*图：后台工具完成与智能体唤醒时序*

来源：[src/agentscope/app/_service/_chat.py:45-52]()、[src/agentscope/app/_bus_ops.py:23-30]()

---

## RAG 与 TTS 集成

`ChatService` 在运行时动态集成检索增强生成与文本转语音能力：
-   **RAG 集成**：使用 `KnowledgeBaseManagerBase` 和会话特定的知识库配置实例化 `RAGMiddleware`，以将相关文档块注入智能体上下文或提供搜索工具 [src/agentscope/app/_service/_chat.py:32]()、[src/agentscope/app/_service/_chat.py:52]()。
-   **TTS 集成**：通过 `get_tts_model` 实例化 `TTSMiddleware`，将 `agent.reply_stream()` 期间生成的文本响应合成为语音音频 [src/agentscope/app/_service/_chat.py:63]()、[src/agentscope/app/_service/_chat.py:52]()。

来源：[src/agentscope/app/_service/_chat.py:32]()、[src/agentscope/app/_service/_chat.py:52]()、[src/agentscope/app/_service/_chat.py:63]()

---

## 会话与工作区服务

为聊天执行流水线提供支持的是专用服务类，它们负责管理高层持久化与沙箱供给 [src/agentscope/app/_service/_session.py:98-140]()。

-   **`SessionService`**：管理会话 CRUD 操作、会话列表、历史裁剪和级联清除（通过 `StorageBase` 删除关联的存储记录、向量索引和消息总线队列）[src/agentscope/app/_service/_session.py:98-140]()。它计算统一的 `SessionStatus` 指示符，将来自消息总线的集群存活状态与持久化的挂起状态相结合 [src/agentscope/app/_service/_session.py:61-96]()：
    -   `RUNNING`：集群中的某个 Worker 持有该会话的运行租约 [src/agentscope/app/_service/_session.py:78-80]()。
    -   `IDLE`：没有 Worker 正在运行该会话，且上下文未处于挂起状态 [src/agentscope/app/_service/_session.py:81-83]()。
    -   `AWAITING_PERMISSION`：持久化的上下文尾部存在等待人工权限（HITL）的工具调用 [src/agentscope/app/_service/_session.py:83-85]()。
    -   `AWAITING_EXTERNAL_RESULT`：持久化的上下文尾部存在已分派给外部执行器的工具调用 [src/agentscope/app/_service/_session.py:86-90]()。
-   **`WorkspaceService`**：直接与 `WorkspaceManagerBase` 交互，以供给、重置和检查与用户会话或智能体关联的沙箱环境。它处理文件暂存、MCP 服务器绑定和 Skill 索引同步。

来源：[src/agentscope/app/_service/_session.py:61-140]()

---
