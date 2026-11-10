# 前端架构与 API 客户端

## 目的与范围
本页介绍 AgentScope Web UI 的架构，这是一个使用 **React**、**Vite** 和 **TypeScript** 构建的单页应用（`[examples/web_ui/frontend/src/App.tsx:1-96]()`）。文中详述了路由引擎、API 客户端模块、TypeScript 契约类型（`[examples/web_ui/frontend/src/api/types.ts:1-225]()`）、`useMessages` 中的 Server-Sent Events（SSE）消费（`[examples/web_ui/frontend/src/hooks/useMessages.ts:110-140]()`）、国际化以及样式工具。

---

## 应用路由与组件结构

前端应用通过 `createBrowserRouter` 使用 **React Router**，以 URL 路径段驱动应用状态，并管理聊天会话、调度、通道、凭据、MCP Hub、技能 Hub 和知识库的路由（`[examples/web_ui/frontend/src/App.tsx:35-66]()`）。

应用初始化与 Provider 包装在 `App.tsx` 中配置，将路由器包裹在 `@tanstack/react-query` 的 `QueryClientProvider`、Onborda 导览 Provider 以及 `UploadProvider` 之中（`[examples/web_ui/frontend/src/App.tsx:78-93]()`）。`RouteError` 组件充当路由级错误边界，它捕获 `Outlet` 区域内的渲染故障，而不会使常驻的导航框架崩溃（`[examples/web_ui/frontend/src/components/error/RouteError.tsx]()`、`[examples/web_ui/frontend/src/App.tsx:35-46]()`）。此外，聊天页面结构依赖 `[examples/web_ui/frontend/src/pages/chat/index.tsx]()` 中的外层壳（`ChatPageInner`），它协调由 URL 推导出的参数（`agentId`、`sessionId`、`memberId`），并在侧边栏与视口挂载之间同步会话状态（`[examples/web_ui/frontend/src/pages/chat/index.tsx:92-144]()`）。

Title: "路由与组件架构"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace: Application Root & Routing"
        RootApp["App Entry Point"]
        Router["React Router Engine"]
        ErrorB["Route Error Boundary"]
    end

    subgraph "CodeEntitySpace: Implementation Files"
        App["App.tsx"]
        AppLayout["AppLayout.tsx"]
        RouteError["RouteError.tsx"]
        ChatPage["ChatPage (index.tsx)"]
        SchedulePage["SchedulePage (index.tsx)"]
        CredentialPage["CredentialPage (index.tsx)"]
        SetupPage["SetupPage (index.tsx)"]
        MCPHubPage["MCPHubPage (mcp/index.tsx)"]
        SkillHubPage["SkillHubPage (skill/index.tsx)"]
        KnowledgePage["KnowledgePage (knowledge/index.tsx)"]
        ChannelPage["ChannelPage (channel/index.tsx)"]
    end

    RootApp --> App
    App --> Router
    Router --> AppLayout
    AppLayout --> ErrorB
    ErrorB --> RouteError
    Router --> ChatPage
    Router --> SchedulePage
    Router --> CredentialPage
    Router --> SetupPage
    Router --> MCPHubPage
    Router --> SkillHubPage
    Router --> KnowledgePage
    Router --> ChannelPage
```
Sources: `[examples/web_ui/frontend/src/App.tsx:35-96]()`, `[examples/web_ui/frontend/src/pages/chat/index.tsx:92-144]`, `[examples/web_ui/frontend/src/pages/credential/index.tsx]()`

---

## API 客户端与类型系统

与 FastAPI 后端的通信通过 `src/api/` 中的模块化 API 服务封装进行，这些封装由统一的 fetch 客户端（`client.ts`）支撑，并配合 `types.ts` 中严格镜像后端 Pydantic 模型的 TypeScript 接口。

### 核心契约（`types.ts`）
`[examples/web_ui/frontend/src/api/types.ts]()` 文件定义了以契约方式将前端绑定到后端 API schema 的 TypeScript 接口。

-   **`RecordBase`**：面向类记录实体的基础接口，提供 `id`、`created_at` 和 `updated_at`（`[examples/web_ui/frontend/src/api/types.ts:3-7]()`）。
-   **`ChatModelConfig`**：指定聊天模型配置（`type`、`credential_id`、`model`、`parameters`）（`[examples/web_ui/frontend/src/api/types.ts:9-15]()`）。
-   **`TTSModelConfig`**：文本转语音模型配置参数（`[examples/web_ui/frontend/src/api/types.ts:17-22]()`）。
-   **`RealtimeModelConfig`**：实时语音模型配置（`[examples/web_ui/frontend/src/api/types.ts:24-29]()`）。
-   **`ContextConfig`**：上下文管理参数，例如 `trigger_ratio`、`reserve_ratio`、`tool_result_limit`、`compression_prompt` 和 `summary_template`（`[examples/web_ui/frontend/src/api/types.ts:31-37]()`）。
-   **`ReActConfig`**：ReAct 循环配置（`max_iters`、`stop_on_reject`）（`[examples/web_ui/frontend/src/api/types.ts:39-42]()`）。
-   **`InviteConfig`**：智能体邀请参数（`invitable`、`invite_description`）（`[examples/web_ui/frontend/src/api/types.ts:44-47]()`）。
-   **`AgentData`**：封装智能体身份、`system_prompt` 和 `chat_config`（`[examples/web_ui/frontend/src/api/types.ts:61-66]()`）。
-   **`AgentView`**：在 `RecordBase` 基础上扩展 `AgentData`、`user_id` 以及 `editable` 权限标志（`[examples/web_ui/frontend/src/api/types.ts:68-76]()`）。
-   **`SessionOrigin`**：描述会话创建来源的可辨识联合类型（`'user'`、`'schedule'`、`'channel'`、`'team'`）（`[examples/web_ui/frontend/src/api/types.ts:138-147]()`）。
-   **`SessionConfig`**：特定会话的配置，包括模型配置、工作区 ID 和 `cwd`（`[examples/web_ui/frontend/src/api/types.ts:152-172]()`）。
-   **`SessionRecord`**：持久化会话记录结构，在 `RecordBase` 基础上扩展 `user_id`、`agent_id`、`origin`、`team_id`、`config` 和 `state`（`[examples/web_ui/frontend/src/api/types.ts:177-190]()`）。

### API 客户端模块
`src/api/` 中的 API 模块封装了与后端 FastAPI 路由相对应的 HTTP 操作（`[src/agentscope/app/_router/__init__.py:1-39]()`）。

Title: "API 客户端与数据模型架构"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace: Type Definitions & Services"
        ClientBase["HTTP Client Base"]
        AgentContracts["Agent & Session Models"]
        ApiModules["Domain API Wrappers"]
        BackendRouters["Backend FastAPI Routers"]
    end

    subgraph "CodeEntitySpace: Implementation Files"
        Client["client.ts"]
        Types["types.ts"]
        AgentApi["agent.ts"]
        SessionApi["session.ts"]
        CredentialApi["credential.ts"]
        ChatApi["chat.ts"]
        WorkspaceApi["workspace.ts"]
        HubApi["hub.ts"]
        McpApi["mcp.ts"]
        SkillApi["skill.ts"]
        ScheduleApi["schedule.ts"]
        ModelApi["model.ts"]
        EmbeddingModelApi["embeddingModel.ts"]
        TtsModelApi["ttsModel.ts"]
        KnowledgeBaseApi["knowledgeBase.ts"]
        ChannelApi["channel.ts"]
        HealthApi["health.ts"]
        IndexApi["index.ts"]
        BackendAgentRouter["_agent.py"]
        BackendChatRouter["_chat.py"]
        BackendCredentialRouter["_credential.py"]
        BackendSessionRouter["_session.py"]
        BackendRouterInit["_router/__init__.py"]
    end

    ClientBase --> Client
    AgentContracts --> Types
    ApiModules --> AgentApi
    ApiModules --> SessionApi
    ApiModules --> CredentialApi
    ApiModules --> ChatApi
    ApiModules --> WorkspaceApi
    ApiModules --> HubApi
    ApiModules --> McpApi
    ApiModules --> SkillApi
    ApiModules --> ScheduleApi
    ApiModules --> ModelApi
    ApiModules --> EmbeddingModelApi
    ApiModules --> TtsModelApi
    ApiModules --> KnowledgeBaseApi
    ApiModules --> ChannelApi
    ApiModules --> HealthApi

    IndexApi --> AgentApi
    IndexApi --> SessionApi
    IndexApi --> CredentialApi
    IndexApi --> ChatApi

    AgentApi --> Client
    SessionApi --> Client
    CredentialApi --> Client
    ChatApi --> Client

    AgentApi --> Types
    SessionApi --> Types
    CredentialApi --> Types
    ChatApi --> Types

    BackendRouters --> BackendAgentRouter
    BackendRouters --> BackendChatRouter
    BackendRouters --> BackendCredentialRouter
    BackendRouters --> BackendSessionRouter
    BackendRouterInit --> BackendAgentRouter
    BackendRouterInit --> BackendChatRouter
    BackendRouterInit --> BackendCredentialRouter
    BackendRouterInit --> BackendSessionRouter
    Types --> BackendRouterInit
```
Sources: `[examples/web_ui/frontend/src/api/types.ts:3-225]()`, `[src/agentscope/app/_router/__init__.py:1-39]()`, `[src/agentscope/app/_router/_schema/__init__.py:1-213]()`

---

## 聊天交互界面与 SSE 事件消费

聊天界面通过 `useMessages` 等专用钩子和 UI 组件，协调异步消息流式传输、用户输入以及人机协同（HITL）工具执行确认（`[examples/web_ui/frontend/src/hooks/useMessages.ts:110-140]()`、`[examples/web_ui/frontend/src/components/chat/ChatContent.tsx:63-116]()`、`[examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:61-143]()`）。

-   **URL 驱动的会话状态**：通过 React Router 提取的路由参数（`agentId`、`sessionId`、`memberId`）定义活动上下文并同步会话状态（`[examples/web_ui/frontend/src/pages/chat/index.tsx:92-144]()`）。
-   **Server-Sent Events（SSE）流处理**：实时更新通过 `useMessages` 将智能体执行事件流入消息数组，跟踪回复阶段（`idle`、`streaming`、`interrupting`）并处理子智能体 HITL 的投影（`[examples/web_ui/frontend/src/hooks/useMessages.ts:73-157]()`）。
-   **工具分组与消息气泡**：`ASMessageBubble` 将连续的多个工具调用归为一组，并将它们与各自的工具结果配对（`[examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:81-143]()`）。

Sources: `[examples/web_ui/frontend/src/hooks/useMessages.ts:73-157]()`, `[examples/web_ui/frontend/src/components/chat/ChatContent.tsx:63-116]()`, `[examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:81-143]()`

---

## 国际化（i18n）

本地化通过 `react-i18next` 管理，维护相互平行的 JSON 字典。

-   **语言字典**：存放于 `[examples/web_ui/frontend/src/i18n/locales/en.json:1-55]()` 和 `[examples/web_ui/frontend/src/i18n/locales/zh.json:1-55]()`，覆盖标准操作（`common.*`）、表单定义、对话框提示与错误分类。
-   **工具摘要**：为执行次数和工具输出实现本地化规则（`[examples/web_ui/frontend/src/i18n/locales/en.json:79-95]()`、`[examples/web_ui/frontend/src/i18n/locales/zh.json:79-95]()`）。
-   **错误本地化**：将上游模型错误、速率限制、认证失败和初始化问题格式化为结构化通知（`[examples/web_ui/frontend/src/i18n/locales/en.json:125-136]()`、`[examples/web_ui/frontend/src/i18n/locales/zh.json:125-136]()`）。

Sources: `[examples/web_ui/frontend/src/i18n/locales/en.json:1-218]()`, `[examples/web_ui/frontend/src/i18n/locales/zh.json:1-274]()`

---

## 工具库与样式

通用 UI 组合依赖工具函数和共享样式辅助：
-   **查询缓存与钩子**：全局客户端配置通过 `@tanstack/react-query` 和 `useSessions` 等自定义钩子，在组件之间管理服务器状态的持久化与同步（`[examples/web_ui/frontend/src/hooks/useSessions.ts:32-112]()`）。
-   **凭据管理**：共享工具和凭据查看组件负责渲染脱敏后的密钥和模型表格（`[examples/web_ui/frontend/src/pages/credential/index.tsx:53-69]()`）。

Sources: `[examples/web_ui/frontend/src/hooks/useSessions.ts:32-112]()`, `[examples/web_ui/frontend/src/pages/credential/index.tsx:53-69]()`

---
