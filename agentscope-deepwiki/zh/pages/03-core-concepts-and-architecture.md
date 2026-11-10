# 核心概念与架构

## 目的与范围
本页说明 AgentScope 2.0 的基本构建块，以及它们如何协同工作以创建可用于生产的智能体应用。你将了解核心架构抽象——统一的 `Agent` 类 `[src/agentscope/agent/_agent.py:117]`、基于块的消息传递（`Msg` 和 `ContentBlock`）`[src/agentscope/message/_base.py:71]`、`Toolkit`、`WorkspaceBase`、`MiddlewareBase`、`PermissionEngine`、`EventType` 流 `[src/agentscope/event/_event.py:25]`、`MessageBus`，以及它们如何组合。我们还会详细介绍 ReAct 推理-行动循环和流式事件模型。

来源：`[src/agentscope/agent/_agent.py:117-203]`、`[src/agentscope/message/_base.py:71-117]`、`[src/agentscope/event/_event.py:25-68]`

---

## 1. 核心抽象与组合

AgentScope 2.0 围绕若干主要类构建，这些类协同处理复杂的多租户推理、工具执行和状态管理。

### 统一的智能体类
AgentScope 的核心编排器是 `Agent` 类 `[src/agentscope/agent/_agent.py:117]`。智能体组合了聊天模型、工具包、权限、运行时配置和状态管理。

**智能体的关键组件**：
- **`model`**：用于生成推理和响应的 `ChatModelBase` 实例 `[src/agentscope/agent/_agent.py:143]`。
- **`toolkit`**：包含已注册工具、模型上下文协议（MCP）服务器和技能的 `Toolkit` 实例 `[src/agentscope/agent/_agent.py:201]`。
- **`state`**：跟踪对话历史、上下文和权限的 `AgentState` 实例 `[src/agentscope/agent/_agent.py:175]`。
- **`_engine`**：使用智能体权限上下文初始化的 `PermissionEngine`，用于管理工具执行安全性 `[src/agentscope/agent/_agent.py:193]`。
- **`middlewares`**：在关键生命周期钩子处拦截执行的中间件对象列表 `[src/agentscope/agent/_agent.py:148]`。
- **`offloader`**：可选卸载器，用于将压缩上下文或大型工具结果移至外部存储后端 `[src/agentscope/agent/_agent.py:196]`。
- **`model_config`**：聊天模型配置，包括回退模型和重试 `[src/agentscope/agent/_agent.py:176]`。
- **`context_config`**：上下文管理配置，包括压缩触发条件和保留比例 `[src/agentscope/agent/_agent.py:177]`。
- **`react_config`**：ReAct 循环配置，例如最大迭代次数 `[src/agentscope/agent/_agent.py:178]`。
- **`injection_config`**：用于将运行时状态（例如时间、任务）注入智能体上下文的配置 `[src/agentscope/agent/_agent.py:179]`。

来源：`[src/agentscope/agent/_agent.py:117-203]`、`[src/agentscope/agent/_config.py:51-165]`、`[src/agentscope/state/_state.py:32-203]`

---

## 2. 消息协议与内容块

AgentScope 中的通信使用 `Msg` 类 `[src/agentscope/message/_base.py:71]`。消息不是原始字符串，而是包含 `ContentBlock` 项的结构化列表 `[src/agentscope/message/_base.py:80]`。

### 内容块类型
- **`TextBlock`**：保存文本内容或输出片段 `[src/agentscope/message/_block.py:13]`。
- **`ThinkingBlock`**：包含模型的内部推理链或扩展思考输出 `[src/agentscope/message/_block.py:24]`。
- **`ToolCallBlock`**：表示模型请求调用特定工具，包含 JSON 参数和生命周期状态（`ToolCallState`）`[src/agentscope/message/_block.py:50]`。
- **`ToolResultBlock`**：存储工具执行的输出，同时支持文本分块和多模态数据 `[src/agentscope/message/_block.py:69]`。
- **`DataBlock`**：通过 `Base64Source` 或 `URLSource` 处理二进制媒体（图像、音频、视频）`[src/agentscope/message/_block.py:35]`。
- **`HintBlock`**：注入的上下文或系统提示，用于运行时通知或后台记忆检索 `[src/agentscope/message/_block.py:88]`。

`Msg` 类还包括 `id`、`created_at`、`metadata`、`usage`、`finished_at`、`finished_reason`、`structured_output` 和 `error` 字段，用于跟踪消息的生命周期和结果 `[src/agentscope/message/_base.py:84-117]`。

来源：`[src/agentscope/message/_base.py:71-117]`、`[src/agentscope/message/_block.py:13-96]`

---

## 3. ReAct 推理-行动循环与事件流

AgentScope 智能体通过由流式生成器方法驱动的自动化推理-行动（ReAct）循环来执行任务 `[src/agentscope/agent/_agent.py:290]`。执行过程会发出由 `EventType` 枚举定义的细粒度 `AgentEvent` 对象流 `[src/agentscope/event/_event.py:25]`。

### 事件流生命周期
标题："智能体事件流生命周期"
```mermaid
sequenceDiagram
    participant A as "Agent[_agent.py]"
    participant M as "ChatModelBase[_model_response.py]"
    participant E as "AgentEvent[_event.py]"
    
    A->>E: "EventType.REPLY_START"
    loop "ReAct Iteration"
        A->>E: "EventType.MODEL_CALL_START"
        M->>E: "EventType.THINKING_BLOCK_START / DELTA / END"
        M->>E: "EventType.TEXT_BLOCK_START / DELTA / END"
        M->>E: "EventType.TOOL_CALL_START / DELTA / END"
        A->>E: "EventType.MODEL_CALL_END"
        
        opt "Tool Execution"
            A->>E: "EventType.TOOL_RESULT_START"
            A->>E: "EventType.TOOL_RESULT_TEXT_DELTA / TOOL_RESULT_DATA_DELTA"
            A->>E: "EventType.TOOL_RESULT_END"
        end
        opt "Human-in-the-Loop"
            A->>E: "EventType.REQUIRE_USER_CONFIRM"
            User->>A: "UserConfirmResultEvent"
        end
        opt "External Execution"
            A->>E: "EventType.REQUIRE_EXTERNAL_EXECUTION"
            ExternalSystem->>A: "ExternalExecutionResultEvent"
        end
        opt "Context Compression"
            A->>E: "EventType.HINT_BLOCK"
        end
    end
    A->>E: "EventType.REPLY_END"
```
来源：`[src/agentscope/agent/_agent.py:36-66]`、`[src/agentscope/event/_event.py:25-68]`、`[tests/middleware_test.py:183-197]`、`[tests/hitl_user_confirmation_test.py:158-172]`、`[tests/compress_context_test.py:26-27]`

---

## 4. 中间件系统与钩子点

中间件（`MiddlewareBase`）允许开发者在不修改核心源代码的情况下拦截和修改智能体行为。

### 钩子点与洋葱模式
中间件在若干异步钩子点上采用洋葱模式包裹执行：
- **`on_reply`**：包裹整个回复生成生成器 `[src/agentscope/middleware/_base.py:68]`。
- **`on_reasoning`**：拦截模型推理周期 `[src/agentscope/middleware/_base.py:101]`。
- **`on_acting`**：拦截单个工具调用执行 `[src/agentscope/middleware/_base.py:124]`。
- **`on_model_call`**：拦截发往 `ChatModelBase` 的原始 API 请求 `[src/agentscope/middleware/_base.py:24]`。
- **`on_system_prompt`**：动态修改或扩展系统提示词 `[src/agentscope/middleware/_base.py:28]`。
- **`on_check_permission`**：拦截权限评估 `[src/agentscope/middleware/_base.py:170]`。
- **`on_compress_context`**：管理上下文压缩工作流 `[src/agentscope/middleware/_base.py:25]`。

来源：`[src/agentscope/middleware/_base.py:13-179]`、`[tests/middleware_test.py:43-123]`

---

## 5. 支撑性架构子系统

### 工具包与工具编排
`Toolkit` 类管理工具注册、模式生成（`get_tool_schemas()`）以及统一的异步/同步执行（`call_tool()`）。工具可以是通过 `FunctionTool` 包装的标准 Python 函数、外部工具或 MCP 工具。工具包还管理用于组织工具的工具组和用于加载技能的加载器。

### 工作区与沙箱化
工作区系统通过工作区基类子类提供沙箱化执行环境。它隔离文件系统变更、管理技能，并将工作区指令注入智能体运行时。卸载器接口用于将大数据（例如压缩上下文或工具结果）卸载到外部存储。

### 权限引擎
`PermissionEngine` 根据用户定义或默认的权限规则（`PermissionRule`）评估工具调用，返回 `PermissionDecision`（`ALLOW`、`DENY` 或 `ASK`）；当需要时，会触发人机协同（HITL）确认工作流 `[src/agentscope/agent/_agent.py:193]`、`[tests/agent_basic_test.py:46-56]`。

### 消息总线
在多智能体和部署服务中，跨会话和跨智能体的通信由 `MessageBus` 抽象中介（提供分布式 Redis 和内存代理的具体实现），负责实时事件广播和消息路由。

来源：`[src/agentscope/agent/_agent.py:106-193]`、`[tests/agent_basic_test.py:46-56]`

---

## 6. 组件交互架构

以下示意图将自然语言概念映射到代码库中精确的代码实体：

标题："AgentScope 2.0 核心实体映射"
```mermaid
graph TB
    subgraph "Execution_Space"
        Agent["Agent[_agent.py]"]
        ReActLoop["Agent._react_loop()"]
    end
    
    subgraph "Code_Entity_Space"
        Toolkit["Toolkit"]
        ChatModel["ChatModelBase"]
        PermissionEngine["PermissionEngine"]
        Workspace["WorkspaceBase"]
        Offloader["Offloader"]
    end
    
    subgraph "Data_Space"
        Msg["Msg[_base.py]"]
        ContentBlock["ContentBlock[_block.py]"]
        AgentState["AgentState[_state.py]"]
        ToolContext["ToolContext[_state.py]"]
        ReplyContext["ReplyContext[_state.py]"]
        ContextConfig["ContextConfig[_config.py]"]
        ReActConfig["ReActConfig[_config.py]"]
        ModelConfig["ModelConfig[_config.py]"]
        InjectionConfig["InjectionConfig[_config.py]"]
    end

    Agent --> ReActLoop
    Agent --> ChatModel
    Agent --> Toolkit
    Agent --> PermissionEngine
    Agent --> Workspace
    Agent --> Offloader
    Agent --> AgentState
    AgentState --> ToolContext
    AgentState --> ReplyContext
    Agent --> ContextConfig
    Agent --> ReActConfig
    Agent --> ModelConfig
    Agent --> InjectionConfig
    ReActLoop --> Msg
    Msg --> ContentBlock
    Toolkit --> ToolContext
    PermissionEngine --> ToolContext
    Workspace --> Offloader
```
来源：`[src/agentscope/agent/_agent.py:117-203]`、`[src/agentscope/message/_base.py:71-117]`、`[src/agentscope/message/_block.py:13-96]`、`[src/agentscope/state/_state.py:32-203]`、`[src/agentscope/agent/_config.py:51-165]`

标题："智能体运行时流程到代码的映射"
```mermaid
graph LR
    UserRequest["User Request (Msg)"] --> AgentReply["Agent.reply_stream()"]
    AgentReply --> ReActLoop["Agent._react_loop()"]
    ReActLoop --> ModelCall["ChatModelBase._call_api()"]
    ModelCall --> ToolCallBlock["ToolCallBlock"]
    ToolCallBlock --> PermissionCheck["PermissionEngine.check()"]
    PermissionCheck --> ToolkitCallTool["Toolkit.call_tool()"]
    ToolkitCallTool --> ToolExec["ToolBase.__call__()"]
    ToolExec --> ToolResultBlock["ToolResultBlock"]
    ReActLoop --> ContextCompression["Agent._compress_context()"]
    ContextCompression --> SummarySchema["SummarySchema[_config.py]"]
    AgentReply --> FinalMsg["Final Msg"]
```
来源：`[src/agentscope/agent/_agent.py:290-354]`、`[src/agentscope/agent/_config.py:9-49]`

### 核心概念到代码实体映射

| 概念 | 主要类 / 接口 | 文件路径 |
|---------|-------------------------|-----------|
| 中央编排器 | `Agent` | `[src/agentscope/agent/_agent.py:117]` |
| 工具管理 | `Toolkit` | `[src/agentscope/tool/_toolkit.py:66]` |
| 安全与权限 | `PermissionEngine` | `[src/agentscope/permission/_permission.py:13]` |
| 结构化消息 | `Msg` | `[src/agentscope/message/_base.py:71]` |
| 沙箱工作区 | `WorkspaceBase` | `[src/agentscope/workspace/_base.py:13]` |
| 事件流 | `EventType` / `AgentEvent` | `[src/agentscope/event/_event.py:25]` |
| 智能体状态 | `AgentState` | `[src/agentscope/state/_state.py:220]` |
| 工具上下文 | `ToolContext` | `[src/agentscope/state/_state.py:32]` |
| 回复上下文 | `ReplyContext` | `[src/agentscope/state/_state.py:182]` |
| 上下文配置 | `ContextConfig` | `[src/agentscope/agent/_config.py:51]` |

来源：`[src/agentscope/agent/_agent.py:73-203]`、`[src/agentscope/event/_event.py:25-68]`、`[src/agentscope/message/_base.py:71]`、`[src/agentscope/state/_state.py:32-229]`、`[src/agentscope/agent/_config.py:51-165]`

---
