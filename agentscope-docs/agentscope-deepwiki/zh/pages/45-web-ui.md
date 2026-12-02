# Web 界面（Web UI）

AgentScope Web UI 是面向智能体服务的生产级 React 配套应用。它提供了图形界面，用于管理智能体、配置模型凭据，并通过功能丰富的聊天界面与智能体会话交互。它基于 **React 19** 和 **Vite** 构建，并采用包括 **Tailwind CSS**、**Shadcn UI** 和 **Lucide**（图标库）在内的现代技术栈 [examples/web_ui/frontend/package.json:13-43](), [examples/web_ui/frontend/package.json:63-64](), [examples/web_ui/frontend/package.json:68-69](), [examples/web_ui/frontend/src/App.tsx:1-96]()。路由由 `react-router-dom` 管理，并具备健壮的路由级错误边界（`RouteError`）与多租户初始化流程 [examples/web_ui/frontend/src/App.tsx:35-66](), [examples/web_ui/frontend/src/components/error/RouteError.tsx:28-58]()。

本页旨在提供 Web UI 架构、核心功能区域，以及前端组件如何与后端智能体服务协同的高层概览。深入的技术细节请参阅下方链接的子页面。

*   [前端架构与 API 客户端](#8.1) —— React/Vite 结构、路由、API 客户端模块（`examples/web_ui/frontend/src/api/types.ts`）以及 SSE 事件消费。
*   [聊天组件与工具渲染器](#8.2) —— ChatViewport、ChatContent、ASMessageBubble、TextInput 以及工具渲染器组件。
*   [智能体与凭据管理 UI](#8.3) —— AgentDialog、SchemaForm（`examples/web_ui/frontend/src/components/form/SchemaForm.tsx`）以及凭据对话框。
*   [面板系统与工作区 UI](#8.4) —— PanelDock 布局、TaskPanel、PermissionPanel、SkillPanel 以及 MCP Hub 浏览。

Sources: [examples/web_ui/frontend/src/App.tsx:1-96](), [examples/web_ui/frontend/src/components/error/RouteError.tsx:28-58]()

### 核心功能区域

*   **聊天界面**：支持多会话的聊天界面，提供流式文本、“思考”块，以及针对工具输入和输出的专用渲染器。详细信息请参阅 [聊天组件与工具渲染器](#8.2)。
*   **智能体与团队管理**：对智能体进行 CRUD 操作，并实时可视化智能体团队，包括下钻到工作成员级别的会话 [examples/web_ui/frontend/src/api/types.ts:43-50](), [examples/web_ui/frontend/src/api/types.ts:143-149]()。
*   **模型与凭据配置**：跨不同提供方管理 API 密钥和模型参数 [examples/web_ui/frontend/src/api/types.ts:9-14]()。
*   **知识库管理**：用于创建知识库并配置会话级 RAG 设置的界面 [examples/web_ui/frontend/src/api/types.ts:162-163]()。
*   **面板系统**：灵活、可停靠的布局（`PanelDock`），可通过 `TaskPanel` 监控任务、通过 `PermissionPanel` 查看权限，以及管理工作区资源，如 MCP 服务器（`McpPanel`）与技能（`SkillPanel`）[examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209](), [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:65-72](), [examples/web_ui/frontend/src/components/panel/PermissionPanel.tsx:154-156](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88]()。详细信息请参阅 [面板系统与工作区 UI](#8.4)。
*   **Hub 浏览**：UI 提供专用页面来浏览和管理 MCP Hub（`/mcp`）与技能 Hub（`/skill`），这些 Hub 在部署时注册到服务器上 [examples/web_ui/frontend/src/App.tsx:55-58](), [examples/web_ui/frontend/src/hooks/useMCPHubs.ts:14-19](), [examples/web_ui/frontend/src/hooks/useSkillHubs.ts:14-19]()。
*   **国际化**：通过 `react-i18next` 完整支持英文和中文 [examples/web_ui/frontend/package.json:29-43]()。

Sources: [examples/web_ui/frontend/src/App.tsx:35-66](), [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209](), [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:65-72](), [examples/web_ui/frontend/src/components/panel/PermissionPanel.tsx:154-156](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88](), [examples/web_ui/frontend/src/hooks/useMCPHubs.ts:14-19](), [examples/web_ui/frontend/src/hooks/useSkillHubs.ts:14-19]()

### 系统实体映射

下图将自然语言层面的配置概念映射到 `types.ts` 中对应的 TypeScript 定义以及 React 路由结构（`App.tsx`）。

**实体关系图**
```mermaid
classDiagram
    class AgentView {
        +string id
        +AgentData data
        +boolean editable
    }
    class AgentData {
        +string name
        +string system_prompt
        +ContextConfig context_config
        +ReActConfig react_config
        +InviteConfig invite_config
    }
    class SessionRecord {
        +string id
        +string agent_id
        +SessionConfig config
        +AgentState state
        +SessionSource source
    }
    class SessionConfig {
        +string name
        +string workspace_id
        +ChatModelConfig chat_model_config
        +TTSModelConfig tts_model_config
    }
    class ChatModelConfig {
        +string type
        +string credential_id
        +string model
        +Record parameters
    }
    class RoutePaths {
        +string "/chat/:agentId?/:sessionId?/:memberId?"
        +string "/schedule"
        +string "/channel"
        +string "/credential"
        +string "/mcp/:hubId?"
        +string "/skill/:hubId?"
        +string "/knowledge/:kbId?"
        +string "/setup"
    }

    AgentView "1" *-- "1" AgentData : "contains"
    SessionRecord "n" --> "1" AgentView : "belongs_to"
    SessionRecord "1" *-- "1" SessionConfig : "configured_by"
    SessionConfig "1" *-- "1" ChatModelConfig : "uses"
    AgentData "1" *-- "1" InviteConfig : "defines_borrowing"
    RoutePaths "1" -- "1" AppLayout : "renders"
    RoutePaths "1" -- "1" SetupPageRoute : "renders"
```
Sources: [examples/web_ui/frontend/src/api/types.ts:9-14](), [examples/web_ui/frontend/src/api/types.ts:43-60](), [examples/web_ui/frontend/src/api/types.ts:116-152](), [examples/web_ui/frontend/src/App.tsx:35-66]()

---

### 8.1 前端架构与 API 客户端

前端采用模块化架构，使用 `react-router-dom` 进行导航，URL 是智能体与会话选择的唯一事实来源 [examples/web_ui/frontend/src/App.tsx:35-66]()。与后端的通信由 `types.ts` 中定义的类型化 API 模块与契约负责。事件消费通过 SSE 流管理，这些流处理 `AgentEvent` 载荷以实时更新 UI 状态。

详细信息请参阅 [前端架构与 API 客户端](#8.1)。

Sources: [examples/web_ui/frontend/src/App.tsx:35-66](), [examples/web_ui/frontend/src/api/types.ts:1-226]()

---

### 8.2 聊天组件与工具渲染器

聊天体验针对不同的内容块采用专用渲染。`ASMessageBubble` 处理智能体与用户消息，包括思考时长和音频播放。工具渲染器显示各工具特有的输出，而确认卡片和 HITL 控件则提供人机协同的交互流程 [examples/web_ui/frontend/src/components/chat/TextInput.tsx:51-100]()。

详细信息请参阅 [聊天组件与工具渲染器](#8.2)。

Sources: [examples/web_ui/frontend/src/components/chat/TextInput.tsx:51-100]()

---

### 8.3 智能体与凭据管理 UI

智能体和凭据的管理通过动态对话框与 schema 驱动的表单（`SchemaForm`）实现，这些表单消费 JSON Schema 定义，为模型参数和智能体配置渲染结构化输入。

详细信息请参阅 [智能体与凭据管理 UI](#8.3)。

Sources: [examples/web_ui/frontend/src/App.tsx:35-66]()

---

### 8.4 面板系统与工作区 UI

UI 提供了灵活的可停靠面板系统（`PanelDock`），它依据 `PanelKey` 映射动态排列列与面板 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:16-63](), [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189]()。专用面板包括用于 MCP 客户端的 `McpPanel` [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209]()、用于已装备技能的 `SkillPanel` [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:65-72]()、用于安全上下文的 `PermissionPanel` [examples/web_ui/frontend/src/components/panel/PermissionPanel.tsx:154-156]()，以及用于跟踪任务与执行依赖的 `TaskPanel` [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88]()。

详细信息请参阅 [面板系统与工作区 UI](#8.4)。

Sources: [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:16-63](), [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209](), [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:65-72](), [examples/web_ui/frontend/src/components/panel/PermissionPanel.tsx:154-156](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88]()

### 组件通信流程

下图将面向用户的面板操作与布局变更映射到底层的 React 组件，如 `PanelDock`、`McpPanel` 和 `TaskPanel`。

**停靠面板布局与交互流程**
```mermaid
sequenceDiagram
    participant User as "User(Browser)"
    participant Dock as "PanelDock"
    participant Task as "TaskPanel"
    participant Mcp as "McpPanel"
    participant HubApi as "hubApi"
    participant UseMCPHubs as "useMCPHubs"
    participant UseSkillHubs as "useSkillHubs"

    User->>Dock: "Toggle Panel (PanelKey)"
    Dock->>Dock: "Update layout Record[][] state"
    alt PanelKey is "plan"
        Dock->>Task: "Render TaskPanel (TaskContext)"
        Task-->>User: "Display tasks & completion badges"
    else PanelKey is "mcp"
        Dock->>UseMCPHubs: "Call useMCPHubs()"
        UseMCPHubs->>HubApi: "hubApi.mcp.listHubs()"
        HubApi-->>UseMCPHubs: "MCPHub[]"
        UseMCPHubs-->>Mcp: "Render McpPanel (hubs: MCPHub[])"
        Mcp-->>User: "Display MCP servers & tool lists"
    else PanelKey is "skill"
        Dock->>UseSkillHubs: "Call useSkillHubs()"
        UseSkillHubs->>HubApi: "hubApi.skill.listHubs()"
        HubApi-->>UseSkillHubs: "SkillHub[]"
        UseSkillHubs-->>SkillPanel: "Render SkillPanel (hubs: SkillHub[])"
        SkillPanel-->>User: "Display skill hubs & available skills"
    end
```
Sources: [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88](), [examples/web_ui/frontend/src/hooks/useMCPHubs.ts:14-19](), [examples/web_ui/frontend/src/hooks/useSkillHubs.ts:14-19]()

---
