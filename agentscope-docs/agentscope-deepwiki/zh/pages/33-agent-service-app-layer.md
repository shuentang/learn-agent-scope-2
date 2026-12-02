# 智能体服务（应用层）

智能体服务层提供了基于 FastAPI 的、可用于生产的多租户环境，用于部署智能体。它将框架从本地脚本执行模型转变为面向服务的架构，负责管理智能体的生命周期、持久化、后台执行以及通道集成 [src/agentscope/app/_app.py:113-140]()。

该服务围绕“服务-管理器”模式构建：**路由**负责处理 HTTP/SSE 通信，**服务**封装智能体装配与执行的业务逻辑（`ChatService` [src/agentscope/app/_service/_chat.py:140-195]()、`SessionService`、`WorkspaceService`），**管理器**负责处理有状态资源，例如会话、工作区和后台任务（`ChatRunRegistry`、`WorkspaceManagerBase`、`SchedulerManager`）[src/agentscope/app/_lifespan.py:38-103]()。

---

## 应用工厂与路由

应用通过 `create_app()` 工厂函数初始化 [src/agentscope/app/_app.py:113-140]()。该函数使用一整套内置路由（`agent_router`、`chat_router`、`session_router`、`credential_router`、`model_router`、`tts_model_router`、`schedule_router`、`knowledge_base_router`、`skill_router`、`mcp_router`、`hub_router`、`channel_router` 和 `workspace_router`）配置 `FastAPI` 实例 [src/agentscope/app/_app.py:17-35]()，并通过 `lifespan` 处理器管理应用生命周期 [src/agentscope/app/_lifespan.py:38-49]()。依赖注入由 `deps.py` 中的模块化辅助函数处理 [src/agentscope/app/deps.py:1-232]()。

**图：应用工厂初始化与代码实体**

```mermaid
graph TD
    subgraph "Natural Language Space: App Initialization"
        AppFactory["App Factory"] --> FastAPICore["FastAPI Server"]
        LifespanManager["Lifespan Manager"] --> ResourceStack["Async Exit Stack"]
    end

    subgraph "Code Entity Space: Implementation Modules"
        FastAPICore --> CreateApp["create_app in src/agentscope/app/_app.py:113-140"]
        ResourceStack --> LifespanFn["lifespan in src/agentscope/app/_lifespan.py:38-49"]
        CreateApp --> Routers["Built-in Routers in src/agentscope/app/_app.py:17-35"]
        CreateApp --> Deps["Dependency Injection in src/agentscope/app/deps.py:1-232"]
    end
```
来源：[src/agentscope/app/_app.py:17-140]()、[src/agentscope/app/_lifespan.py:38-49]()、[src/agentscope/app/deps.py:1-232]()

详情请参阅 [应用工厂与路由](#6.1)。

---

## 存储层与消息总线

存储层为多租户服务提供持久化骨干，定义了 `StorageBase` 抽象接口，用于对智能体、会话、凭据和调度进行 CRUD 操作。此外，`MessageBus` 充当实时传输层，处理事件扇出、分布式会话锁定和跨进程通信 [src/agentscope/app/_service/_chat.py:140-195]()。实现包括 `RedisStorage`、`AsyncSQLAlchemyStorage` 以及 `RedisMessageBus` / `InMemoryMessageBus` [src/agentscope/app/storage/__init__.py:86-140]()。

来源：[src/agentscope/app/_service/_chat.py:140-195]()、[src/agentscope/app/storage/__init__.py:86-140]()

详情请参阅 [存储层与消息总线](#6.2)。

---

## 会话管理与聊天执行

执行由 `ChatService` 协调 [src/agentscope/app/_service/_chat.py:140-195]()。与本地执行不同，服务层使用即发即忘（fire-and-forget）触发方式，同时事件通过 SSE 连接流式传输给客户端。系统在智能体构建期间装配 `InboxMiddleware`、`StateChangeMiddleware` 和 `ToolOffloadMiddleware` 等中间件 [src/agentscope/app/_service/_chat.py:45-51]()，而 `ChatRunRegistry` 按进程跟踪活动任务 [src/agentscope/app/_lifespan.py:84-89]()。

**图：聊天执行与会话管理**

```mermaid
graph TD
    subgraph "Natural Language Space: Chat Execution"
        ClientReq["Client Request"] --> ChatRouter["Chat Router Endpoint"]
        ChatRouter --> ChatServiceRun["Chat Service Execution"]
    end

    subgraph "Code Entity Space: Implementation Classes"
        ChatRouter --> ChatRouteImpl["chat_router in src/agentscope/app/_router/_chat.py"]
        ChatServiceRun --> ChatServiceClass["ChatService in src/agentscope/app/_service/_chat.py:140-195"]
        ChatServiceClass --> RunRegistry["ChatRunRegistry in src/agentscope/app/_lifespan.py:84-89"]
        ChatServiceClass --> MessageBusImpl["MessageBus in src/agentscope/app/message_bus.py"]
    end
```
来源：[src/agentscope/app/_service/_chat.py:45-195]()、[src/agentscope/app/_lifespan.py:84-89]()

详情请参阅 [会话管理与聊天执行](#6.3)。

---

## 调度器与计划任务

`SchedulerManager` 使用 `APScheduler` 管理基于 cron 的智能体触发器，使智能体能够执行自主操作 [src/agentscope/app/_lifespan.py:94-102]()。当调度触发时，它将 `HintBlock` 推送到目标会话的收件箱，并通过 `MessageBus` 将唤醒信号入队。调度以 `ScheduleRecord` 实例的形式持久化，并通过调度路由端点对外暴露 [src/agentscope/app/_lifespan.py:94-102]()。

来源：[src/agentscope/app/_lifespan.py:94-102]()

详情请参阅 [调度器与计划任务](#6.4)。

---

## 智能体团队

AgentScope 支持多智能体团队架构，其中 Leader 智能体可以使用 `SubAgentTemplate` 蓝图生成 Worker 智能体 [src/agentscope/app/_types.py:114-181]()。团队管理由 `TeamCreate`、`AgentCreate`、`AgentInvite`、`TeamSay` 和 `TeamDelete` 等工具驱动。成员通过 `TeamSay` 通信，消息经由 `MessageBus` 路由到目标收件箱 [src/agentscope/app/_service/_chat.py:140-195]()。

来源：[src/agentscope/app/_types.py:114-181]()、[src/agentscope/app/_service/_chat.py:140-195]()

详情请参阅 [智能体团队](#6.5)。

---

## Hub 系统

Hub 系统允许用户从远程注册表浏览 Skill 和 MCP 服务器等资源，并将其安装到本地工作区。它定义了抽象接口（`HubBase`、`MCPHubBase`、`SkillHubBase`）[src/agentscope/app/_app.py:13]()，以及由 `hub_router` 端点和 MCP 渲染服务支持的具体客户端 [src/agentscope/app/_app.py:23]()。

来源：[src/agentscope/app/_app.py:13-23]()

详情请参阅 [Hub 系统](#6.6)。

---

## 通道系统

通道系统将 AgentScope 智能体连接到飞书、Discord 和钉钉等外部即时通讯平台。无状态的 `ChannelGateway` 负责编排事件，`ChannelService` 负责管理 CRUD 操作 [src/agentscope/app/_lifespan.py:139-143]()，`ChannelLifecycleDispatcher` 负责将运行中的实例与存储同步 [src/agentscope/app/_lifespan.py:153-163]()。

来源：[src/agentscope/app/_lifespan.py:139-163]()

详情请参阅 [通道系统](#6.7)。

---

## 资源访问策略

资源访问子系统管理凭据、智能体和知识库的多租户共享 [src/agentscope/app/_lifespan.py:108-112]()。`ResourceAccessService` 将按所有者范围限定的存储读取与 `DenyAllResourceAccessPolicy` 等注入策略相结合 [src/agentscope/app/_app.py:12]()，确保在智能体装配期间跨租户的安全解析。

来源：[src/agentscope/app/_app.py:12]()、[src/agentscope/app/_lifespan.py:108-112]()

详情请参阅 [资源访问策略](#6.8)。

---
