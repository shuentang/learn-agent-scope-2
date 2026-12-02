# 通道系统

AgentScope 2.0 中的通道系统提供了一个可用于生产环境的框架，用于将多智能体应用与外部即时通讯（IM）平台（例如飞书/Lark、Discord 和钉钉）桥接。它将入站消息和交互式 UI 事件规范化为标准 AgentScope 数据结构（`ChannelEvent`、`ChannelConfirmationResultEvent`），通过 `RoutingConfig` 和 `ChannelBinding` 管理会话映射与路由绑定，并使用解耦的流/客户端机制将智能体执行事件流式传回平台客户端。

来源：[src/agentscope/app/channel/_base.py:1-14]()，[src/agentscope/app/channel/_gateway.py:1-18]()

---

## 核心抽象与数据模型

所有通道集成都继承 `src/agentscope/app/channel/_base.py` 中定义的 `ChannelBase` 抽象基类 [src/agentscope/app/channel/_base.py:17-200]()。该架构将长连接管理与有状态智能体执行清晰分离，使平台集成代码能够在隔离的工作进程中运行，或跨分布式集群节点扩展。

*   **`ChannelBase`**：抽象基类，定义连接生命周期（`start_listening`、`aclose`）、配置验证模型（`Credentials` 和 `Config`）以及响应投递钩子（`send_response`）[src/agentscope/app/channel/_base.py:17-200]()。
*   **`ChannelEvent`**：规范化后的入站载荷，封装统一内容块（`TextBlock`、`DataBlock`）、用户 ID（`channel_user_id`）、聊天 ID（`chat_id`）和平台元数据 [src/agentscope/app/channel/_base.py:57-106]()。
*   **`ChannelConfirmationResultEvent`**：规范化来自消息卡片的入站人机协同（HITL）按钮点击或审批决策，将审批路由回挂起的智能体运行 [src/agentscope/app/channel/_base.py:107-143]()。
*   **`ChannelStatus` 与 `ChannelHeartbeat`**：跟踪实时连接健康状况（`stopped`、`connecting`、`connected`、`retrying`、`failed`），并向 `MessageBus` 发布具有定义生存时间（`LIVENESS_TTL_SECS`）的周期性存活报告 [src/agentscope/app/channel/_base.py:144-185]()。
*   **`ChannelCapability`**：声明平台渲染能力（文本、Markdown、图像、文件、交互式组件、流式传输）[src/agentscope/app/channel/_base.py:190-200]()。

**图：入站处理与生命周期架构**
```mermaid
graph TD
    subgraph "Natural-Language-Space"
        User["UserMessageOrClick"]
    end

    subgraph "Platform-Gateway-Space"
        Webhook["WebhookOrWebSocket"]
        Dispatcher["ChannelLifecycleDispatcher"]
        Gateway["ChannelGateway"]
    end

    subgraph "Code-Entity-Space"
        Bus["InMemoryMessageBus"]
        Service["ChannelService"]
        Router["_router/_channel.py"]
        Clients["ChannelClients"]
    end

    subgraph "Execution-Space"
        Agent["AgentReActLoop"]
    end

    User --> Webhook
    Webhook -- "InboundEvent" --> Dispatcher
    Dispatcher -- "start_listening(gateway.process)" --> Gateway
    Gateway -- "process(ChannelEvent)" --> Bus
    Gateway -- "enqueue_run_trigger()" --> Bus
    Bus -- "MessageBusKeys.run_trigger" --> Agent
    Agent -- "AgentEvent stream" --> Clients
    Clients -- "send_response(ChannelEvent, AgentEvent stream)" --> Webhook
    Webhook -- "OutboundMessage" --> User

    Router -- "CRUDOperations" --> Service
    Service -- "notify(channel_id)" --> Dispatcher
```
来源：[src/agentscope/app/channel/_dispatcher.py:54-126]()，[src/agentscope/app/channel/_gateway.py:15-30]()，[src/agentscope/app/channel/_base.py:57-143]()，[src/agentscope/app/_service/_channel.py:99]()

---

## 路由、网关与会话映射

`ChannelGateway`（`src/agentscope/app/channel/_gateway.py`）协调入站处理，将平台事件与路由规则匹配，并派生内部会话 [src/agentscope/app/channel/_gateway.py:46-181]()。

*   **路由与绑定**：使用平台属性或通配符（`*`）将入站事件与 `RoutingConfig` 和 `ChannelBinding` 规则匹配，以解析目标智能体 ID [tests/channel_gateway_test.py:29]()。
*   **会话派生**：将平台聊天标识符（`chat_id`）映射到内部智能体会话，从而按聊天或按聊天用户隔离对话 [src/agentscope/app/channel/_gateway.py:46-180]()。
*   **卡片点击恢复**：当 `ChannelConfirmationResultEvent` 到达时，网关匹配 `tool_call_id`，并通过 `resume_after_decision` 恢复等待中的会话 [src/agentscope/app/channel/_gateway.py:88-181]()。
*   **`ChannelOrigin`**：通过通道创建的会话会记录其来源参数（`ChannelOrigin`），以确保即使在后台上触发或定时唤醒时，回复也能被正确路由回去 [src/agentscope/app/storage/_model/_session.py:44-69]()。

来源：[src/agentscope/app/channel/_gateway.py:46-181]()，[src/agentscope/app/channel/_base.py:107-143]()，[src/agentscope/app/storage/_model/_session.py:44-69]()

---

## 通道生命周期、服务与客户端工厂

管理操作和连接生命周期被划分到无状态 CRUD 服务、节点级调度器和无连接客户端工厂之间。

*   **`ChannelService`**：无状态 CRUD 提供方（`src/agentscope/app/_service/_channel.py`），处理数据库写入、机器人 ID 唯一性检查 [src/agentscope/app/_service/_channel.py:69-81]()，并通过 `MessageBus` 广播生命周期通知事件 [src/agentscope/app/_service/_channel.py:99]()。
*   **`ChannelLifecycleDispatcher`**：按节点将本地通道进程实例与存储记录进行对账（`src/agentscope/app/channel/_dispatcher.py`），为 `start_listening` 生成后台任务，并发布心跳存活状态 [src/agentscope/app/channel/_dispatcher.py:81-98]()。
*   **`ChannelClients`**：工厂，提供无连接通道封装（`src/agentscope/app/channel/_clients.py`），供需要投递出站响应或运行平台工具而无需持有持久 WebSocket 连接的 API 副本或工作进程使用 [tests/channel_clients_test.py:130-195]()。
*   **Channel Stream**：管理智能体事件流（`AgentEvent`）到平台特定消息块或数据块的格式化与流式渲染（`src/agentscope/app/channel/_stream.py`）。

来源：[src/agentscope/app/_service/_channel.py:24-191]()，[src/agentscope/app/channel/_dispatcher.py:54-180]()，[tests/channel_clients_test.py:130-195]()，[src/agentscope/app/channel/_clients.py]()

---

## 平台实现

### 钉钉通道集成
`DingTalkChannel`（`src/agentscope/app/channel/_dingtalk/_channel.py`）使用官方钉钉 Stream SDK 实现持久 WebSocket 连接，并结合轻量级 `_DingTalkOpenAPI` 客户端（`src/agentscope/app/channel/_dingtalk/_openapi.py`）进行媒体下载、上传和卡片渲染 [src/agentscope/app/channel/_dingtalk/_channel.py:83-190]()。

*   **交互式审批卡片**：使用结构化卡片布局（`_card.py`）和跟踪 ID 来管理工具审批工作流 [src/agentscope/app/channel/_dingtalk/_card.py]()
*   **平台工具**：暴露由 OpenAPI 支持的工具（例如 wiki 工作区/节点列表与文档读取），让智能体与钉钉企业知识库交互 [src/agentscope/app/channel/_dingtalk/_openapi.py:31-82]()。

**图：钉钉工具与卡片执行流程**
```mermaid
graph TD
    subgraph "Natural-Language-Space"
        User["UserMessageOrApprovalClick"]
    end

    subgraph "Platform-Gateway-Space"
        Stream["DingTalkStreamSDK"]
        Callback["_parse_card_callback()"]
        OpenAPI["_DingTalkOpenAPI"]
    end

    subgraph "Code-Entity-Space"
        Channel["DingTalkChannel"]
        Gateway["ChannelGateway"]
    end

    subgraph "Execution-Space"
        Agent["AgentReActLoop"]
    end

    User -- "Message" --> Stream
    Stream -- "WebSocketInbound" --> Channel
    Channel -- "ChannelEvent" --> Gateway
    Gateway -- "process(ChannelEvent)" --> Agent
    Agent -- "ToolCall(WikiTool)" --> OpenAPI
    OpenAPI -- "OpenAPIHttpCall" --> Stream
    Stream -- "CardToUser" --> User
    User -- "ClickApprovalButton" --> Stream
    Stream -- "CardCallback" --> Callback
    Callback -- "ChannelConfirmationResultEvent" --> Channel
    Channel -- "ChannelConfirmationResultEvent" --> Gateway
    Gateway -- "resume_after_decision()" --> Agent
```
来源：[src/agentscope/app/channel/_dingtalk/_channel.py:83-190]()，[src/agentscope/app/channel/_dingtalk/_openapi.py:31-82]()，[tests/channel_dingtalk_test.py:132-227]()，[src/agentscope/app/channel/_dingtalk/_card.py]()

### 飞书与 Discord 通道
*   **`FeishuChannel`**：通过 `lark_oapi` 与飞书/Lark 开放平台 Webhook 和事件订阅集成，为审批流程转换交互式消息卡片，并处理多模态图像/文件附件 [src/agentscope/app/channel/_feishu/_channel.py:91-175]()。
*   **`DiscordChannel`**：通过 `discord.py` 网关客户端连接，将 Discord 消息事件和按钮交互映射为统一的 `ChannelEvent` 和 `ChannelConfirmationResultEvent` 流 [src/agentscope/app/channel/_discord/_channel.py]() [src/agentscope/app/channel/_base.py:57-143]()。

来源：[src/agentscope/app/channel/_feishu/_channel.py:91-175]()，[src/agentscope/app/channel/_discord/_channel.py]()，[src/agentscope/app/channel/_base.py:57-143]()

---

## 通道路由器与进程外工作进程

通道系统通过 `channel_router` 暴露管理控制，并支持进程外执行。

*   **API 端点（`channel_router`）**：提供 CRUD 端点（`POST /channels/`、`GET /channels/{id}`、`PATCH /channels/{id}`、`DELETE /channels/{id}`）、存活状态检查和通道类型发现 [src/agentscope/app/_router/_channel.py]() [src/agentscope/app/channel/_errors.py]()。
*   **通道工作进程（`run_channel_worker`）**：生产部署可以在专用工作进程中运行通道适配器，将长连接 WebSocket 与无状态 FastAPI 应用副本分离 [src/agentscope/app/channel/worker/__init__.py]() [src/agentscope/app/channel/_dispatcher.py:54-126]()。

来源：[src/agentscope/app/_router/_schema/_channel.py]()，[src/agentscope/app/channel/worker/__init__.py]()，[src/agentscope/app/_router/_channel.py]()，[src/agentscope/app/channel/_dispatcher.py:54-126]()

---
