# 应用工厂与路由

本页介绍 AgentScope 2.0 应用层，其核心是 `create_app()` 工厂函数 [src/agentscope/app/_app.py:113-140]()。文中详细说明基于 FastAPI 的多租户智能体服务架构，包括所有内置路由、通过 `AsyncExitStack` 进行的生命周期管理 [src/agentscope/app/_lifespan.py:37-49]()、通过 `deps.py` 实现的依赖注入、通过 `MessageBus` 实现的实时传输、协议中间件（`ag-ui`）以及扩展工厂。

---

## 概述与系统架构

AgentScope 2.0 提供基于 FastAPI 的、可用于生产的多租户智能体服务。该架构将 HTTP 路由层与智能体执行（`ChatService`）[src/agentscope/app/_service/_chat.py:140-153]()、实时传输（`MessageBus`）以及持久化后端（`StorageBase`）清晰分离。

### 关键组件

- **`create_app()`**：用于配置和实例化 FastAPI 应用的核心工厂函数，将全局状态装配到 `app.state` 中 [src/agentscope/app/_app.py:113-140]()。
- **`lifespan`**：一个使用 `AsyncExitStack` 的异步上下文管理器，用于管理存储、消息总线、工作区、Hub、Worker 和调度器的启动与关闭顺序 [src/agentscope/app/_lifespan.py:37-103]()。
- **`ChatService`**：聊天运行的单一事实来源，封装智能体装配、持久化和中间件装配 [src/agentscope/app/_service/_chat.py:140-153]()。
- **`deps.py`**：一套完整的 FastAPI 依赖注入函数集合（`get_storage`、`get_message_bus`、`get_chat_service` 等）[src/agentscope/app/deps.py:35-230]()。

**图：自然语言到代码实体映射：应用启动**
```mermaid
graph TD
    UserCode["UserCodeOrUvicorn"] -->|"Calls function"| CreateApp["create_app() [src/agentscope/app/_app.py:113]"]
    CreateApp -->|"Builds instance"| FastAPIApp["FastAPIAppInstance"]
    
    subgraph Code_Entity_Space
        FastAPIApp -->|"Stores in app.state"| Storage["StorageBase [src/agentscope/app/_app.py:114]"]
        FastAPIApp -->|"Stores in app.state"| MessageBus["MessageBus [src/agentscope/app/_app.py:115]"]
        FastAPIApp -->|"Stores in app.state"| WorkspaceManager["WorkspaceManagerBase [src/agentscope/app/_app.py:116]"]
        FastAPIApp -->|"Manages via AsyncExitStack"| Lifespan["lifespan() [src/agentscope/app/_lifespan.py:37]"]
        FastAPIApp -->|"Registers routers"| Routers["agent_router, chat_router, session_router, channel_router ... [src/agentscope/app/_app.py:17-35]"]
    end
```
来源：[src/agentscope/app/_app.py:113-140]()、[src/agentscope/app/_lifespan.py:37-67]()

---

## 应用工厂：`create_app()` 与应用状态

`create_app()` 函数实例化 FastAPI 应用，注册所有内置路由，挂载 ASGI 中间件，并配置路由与依赖注入器所需的 `app.state` 属性 [src/agentscope/app/_app.py:113-140]()。

### 配置参数与辅助函数

- **核心存储与总线**：`storage`（`StorageBase`）、`message_bus`（`MessageBus`）和 `workspace_manager`（`WorkspaceManagerBase`）[src/agentscope/app/_app.py:114-116]()。
- **知识库子系统**：`knowledge_base_manager`、`knowledge_parsers`、`knowledge_chunkers` 和 `blob_store` [src/agentscope/app/_app.py:117-120]()。
- **Hub 注册表**：`mcp_hubs` 和 `skill_hubs` 通过 `_index_hubs()` 建立索引，以保证 `hub_id` 值唯一 [src/agentscope/app/_app.py:61-87,122-123]()。
- **实时 ICE 服务器**：通过 `_load_realtime_ice_servers()` 从显式配置或 `AGENTSCOPE_REALTIME_ICE_SERVERS` 环境变量加载并校验 [src/agentscope/app/_app.py:90-110,136]()。
- **可选服务与标志**：`enable_index_worker`、`enable_channel_worker`、`enable_scheduler`、`extra_credentials`、`extra_middlewares`、`extra_agent_middlewares`、`extra_agent_tools`、`custom_subagent_templates`、`custom_agent_cls`、`resource_access_policy`、`channels` 和 `download_secret` [src/agentscope/app/_app.py:121-139]()。

来源：[src/agentscope/app/_app.py:61-140]()

---

## 生命周期管理与资源生命周期

`lifespan(app: FastAPI)` 异步上下文管理器使用 `AsyncExitStack` 编排应用级资源的初始化与清理 [src/agentscope/app/_lifespan.py:37-49]()。

### 启动顺序与关闭顺序

1. **存储与传输**：进入 `storage` 和 `message_bus` 的异步上下文 [src/agentscope/app/_lifespan.py:61-62]()。
2. **工作区与知识库**：进入 `workspace_manager`、`knowledge_base_manager` 和 `blob_store` [src/agentscope/app/_lifespan.py:63-69]()。
3. **Hub**：进入 `app.state.mcp_hubs` 和 `app.state.skill_hubs` 中的每个 MCP Hub 和 Skill Hub，以维持持久化的注册表连接 [src/agentscope/app/_lifespan.py:73-77]()。
4. **管理器与分发器**：初始化 `BackgroundTaskManager`、`ChatRunRegistry`、`SchedulerManager`、`ResourceAccessService` 以及通道服务（`ChannelService`、`CredentialBindingService`、`ChannelLifecycleDispatcher`）[src/agentscope/app/_lifespan.py:79-165]()。
5. **聊天服务**：使用所有绑定的管理器和后台服务构造 `ChatService` [src/agentscope/app/_lifespan.py:167-171]()。

关闭时，`AsyncExitStack` 会严格按照相反顺序展开所有已进入的上下文，即使启动仅部分成功也能防止资源泄漏 [src/agentscope/app/_lifespan.py:40-45]()。

来源：[src/agentscope/app/_lifespan.py:37-171]()

---

## 依赖注入（`deps.py`）

`src/agentscope/app/deps.py` 模块提供 FastAPI 依赖提供函数，供各路由处理器提取请求作用域的状态和服务 [src/agentscope/app/deps.py:35-230]()。

| 依赖函数 | 返回类型 | 描述 |
| :--- | :--- | :--- |
| `get_current_user_id()` | `str` | 从 `X-User-ID` 请求头提取已认证用户 ID（缺失时返回 401）[src/agentscope/app/deps.py:35-57]() |
| `get_storage()` | `StorageBase` | 从 `request.app.state.storage` 获取存储后端 [src/agentscope/app/deps.py:60-70]() |
| `get_message_bus()` | `MessageBus` | 从 `request.app.state.message_bus` 获取消息总线 [src/agentscope/app/deps.py:72-82]() |
| `get_chat_service()` | `ChatService` | 获取聊天服务实例 [src/agentscope/app/deps.py:84-94]() |
| `get_realtime_service()` | `RealtimeService` | 获取实时智能体装配服务 [src/agentscope/app/deps.py:96-99]() |
| `get_resource_access_service()` | `ResourceAccessService` | 获取资源访问授权服务 [src/agentscope/app/deps.py:101-116]() |
| `get_session_service()` | `SessionService` | 获取会话管理服务 [src/agentscope/app/deps.py:118-129]() |
| `get_workspace_service()` | `WorkspaceService` | 获取工作区文件系统服务 [src/agentscope/app/deps.py:131-141]() |
| `get_chat_run_registry()` | `ChatRunRegistry` | 获取进行中运行的跟踪注册表 [src/agentscope/app/deps.py:143-153]() |
| `get_scheduler_manager()` | `SchedulerManager` | 获取由 APScheduler 支持的调度管理器 [src/agentscope/app/deps.py:155-165]() |
| `get_background_task_manager()` | `BackgroundTaskManager` | 获取后台任务跟踪器 [src/agentscope/app/deps.py:167-180]() |
| `get_sop_service()` | `SOPService` | 获取 SOP 服务实例 [src/agentscope/app/deps.py:182-192]() |
| `get_workspace_manager()` | `WorkspaceManagerBase` | 获取工作区管理器后端 [src/agentscope/app/deps.py:194-204]() |
| `get_download_secret()` | `str` | 获取文件下载令牌签名密钥 [src/agentscope/app/deps.py:206-215]() |
| `get_extra_agent_middlewares()` | `AgentMiddlewareFactory \| None` | 获取额外的智能体中间件工厂 [src/agentscope/app/deps.py:217-230]() |

来源：[src/agentscope/app/deps.py:35-230]()

---

## 内置路由参考

AgentScope 包含由 `create_app()` 挂载的内置 `APIRouter` 实例 [src/agentscope/app/_app.py:17-35]()。

| 路由对象 | 前缀 | 模块源 | 核心用途与操作 |
| :--- | :--- | :--- | :--- |
| `agent_router` | `/agent` | `_agent.py` | 智能体配置 CRUD（`AgentRecord`）[src/agentscope/app/_app.py:18]() |
| `chat_router` | `/chat` | `_chat.py` | 触发聊天执行（`ChatRequest`）[src/agentscope/app/_app.py:20]() |
| `session_router` | `/sessions` | `_session.py` | 会话管理、历史记录与 SSE 流式传输 [src/agentscope/app/_app.py:31]() |
| `credential_router` | `/credential` | `_credential.py` | API 密钥与凭据 CRUD [src/agentscope/app/_app.py:21]() |
| `model_router` | `/model` | `_model.py` | LLM 模型发现与参数设置 [src/agentscope/app/_app.py:27]() |
| `tts_model_router` | `/tts_model` | `_tts_model.py` | 文本转语音模型配置 [src/agentscope/app/_app.py:29]() |
| `embedding_model_router` | `/embedding_model` | `_embedding_model.py` | 嵌入模型列表与维度 [src/agentscope/app/_app.py:25]() |
| `schedule_router` | `/schedule` | `_schedule.py` | 基于 cron 的计划任务 CRUD [src/agentscope/app/_app.py:30]() |
| `workspace_router` | `/workspace` | `_workspace.py` | 文件系统、工具、MCP 和 Skill 检查 [src/agentscope/app/_app.py:34]() |
| `mcp_router` | `/mcp` | `_mcp.py` | Model Context Protocol 客户端管理 [src/agentscope/app/_app.py:26]() |
| `skill_router` | `/skill` | `_skill.py` | Skill 安装与管理 [src/agentscope/app/_app.py:32]() |
| `hub_router` | `/hub` | `_hub.py` | 从 MCP/Skill Hub 浏览和安装 [src/agentscope/app/_app.py:23]() |
| `knowledge_base_router`| `/knowledge_base`| `_knowledge_base.py` | RAG 知识库与文档解析 [src/agentscope/app/_app.py:24]() |
| `channel_router` | `/channel` | `_channel.py` | IM 平台绑定（钉钉、飞书、Discord）[src/agentscope/app/_app.py:19]() |
| `health_router` | `/health` | `_health.py` | 服务存活与就绪状态报告 [src/agentscope/app/_app.py:22]() |
| `realtime_router` | `/realtime` | `_realtime.py` | 实时语音会话配置与 ICE 服务器 [src/agentscope/app/_app.py:28]() |
| `sop_router` | `/sop` | `_sop.py` | 标准作业流程（SOP）状态检查 [src/agentscope/app/_app.py:33]() |

来源：[src/agentscope/app/_app.py:17-35]()

---

## 智能体装配与 `ChatService` 数据流

`ChatService` 是让智能体针对某个会话执行的单一事实来源 [src/agentscope/app/_service/_chat.py:140-153]()。HTTP 聊天触发器和后台唤醒分发器都会调用 `ChatService.run()`，从而通过 `MessageBus.session_run()` 确保一致的持久化、中间件装配和锁定语义。工具包通过 `get_toolkit()` 按轮次动态装配 [src/agentscope/app/_service/_toolkit.py:40-135]()。

**图：自然语言到代码实体映射：聊天执行流程**
```mermaid
graph TD
    UserAction["UserSubmitsChat"] -->|"HTTP POST /chat"| ChatRouter["chat_router"]
    WakeupEvent["ScheduledTrigger"] -->|"Dispatches"| WakeupDispatcher["WakeupDispatcher"]

    subgraph Code_Entity_Space
        ChatRouter -->|"Calls method"| ChatServiceRun["ChatService.run() [src/agentscope/app/_service/_chat.py:140]"]
        WakeupDispatcher -->|"Calls method"| ChatServiceRun
        
        ChatServiceRun -->|"Acquires lock"| MessageBus["MessageBus.session_run()"]
        ChatServiceRun -->|"Assembles toolkit"| Toolkit["get_toolkit() [src/agentscope/app/_service/_toolkit.py:40]"]
        ChatServiceRun -->|"Invokes agent"| AgentReply["Agent.reply_stream()"]
        
        AgentReply -->|"Publishes events"| EventBus["MessageBus.session_publish_event()"]
    end

    EventBus -->|"SSE Stream / Broadcast"| Frontend["FrontendSubscriberClient"]
```
来源：[src/agentscope/app/_service/_chat.py:140-153]()

---

## 协议中间件（`ag-ui`）

AgentScope 包含专用的 ASGI 中间件（`AGUIProtocolMiddleware`），用于桥接内部 `AgentEvent` 数据流与外部 UI 需求（例如 `ag-ui` 协议）[src/agentscope/app/middleware/_protocol/_agui.py:44-68]()。

- **流拦截**：包装 `text/event-stream` HTTP 响应，拦截原始 JSON 数据帧和 SSE 数据帧 [tests/agui_protocol_test.py:73-152]()。
- **协议映射**：将内部事件类型（`ReplyStartEvent`、`ReplyEndEvent`、`TextBlockDeltaEvent`、`ToolCallStartEvent` 等）转换为标准化协议事件（`RUN_STARTED`、`RUN_FINISHED`、`TEXT_DELTA`、`TOOL_CALL_START`）[src/agentscope/app/middleware/_protocol/_agui.py:71-190]()。

来源：[src/agentscope/app/middleware/_protocol/_agui.py:44-190]()、[tests/agui_protocol_test.py:73-152]()

---

## 扩展工厂

`create_app()` 接受多个工厂参数，以便在运行时装配期间动态自定义智能体行为：

- **`AgentMiddlewareFactory`**：一个异步工厂可调用对象，生成会话级或用户级中间件 [src/agentscope/app/_types.py:46-56]()。工厂签名支持 `(user_id, agent_id, session_id)`，或可选地接受 `workspace` [src/agentscope/app/_types.py:46-56]()。
- **`AgentToolFactory`**：一个异步工厂可调用对象，生成动态工具，按会话注册到智能体的工具包中，签名为 `(user_id, agent_id, session_id)`，返回一个可等待的 `ToolBase` 实例列表 [src/agentscope/app/_types.py:58-63]()。
- **`SubAgentTemplate`**：多智能体团队中 Worker 智能体的声明式蓝图，指定提示词、权限上下文和角色边界 [src/agentscope/app/_types.py:114-181]()。
- **`EventProjector`**：策略协议，定义 `maybe_project()`，用于跨会话镜像事件，以支持 HITL 进度跟踪等专用 UI 数据流 [src/agentscope/app/_types.py:66-112]()。

来源：[src/agentscope/app/_types.py:46-181]()

---
