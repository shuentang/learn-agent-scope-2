# 智能体系统

## 目的与范围

智能体系统是 AgentScope 的主要执行引擎，负责协调推理、行动、工具编排、安全权限以及智能体间通信。其核心是统一的 `Agent` 类 [src/agentscope/agent/_agent.py:117-118]()，该类执行 ReAct（Reasoning-Acting，推理-行动）循环，通过 `Toolkit` [src/agentscope/agent/_agent.py:201]() 分发工具调用，通过 `PermissionEngine` [src/agentscope/agent/_agent.py:193]() 强制执行权限，并使用 `AgentEvent` 协议 [src/agentscope/agent/_agent.py:36-66]() 流式传输执行遥测数据。

作为父页面，本节提供智能体子系统的高层架构概览。关于特定组件的深入技术细节，请参阅各自的子页面：
- [智能体类与 ReAct 循环](#2.1) — 记录 `Agent` 类构造函数参数、ReAct 推理-行动循环、通过 `reply_stream()` 进行流式传输，以及 `AgentEvent` 流（`EventType` 枚举，包括 `HintBlockEvent` 和 `CustomEvent` 在内的所有事件类型）。
- [智能体配置](#2.2) — 记录 `ContextConfig`（压缩比例、提示词）、`ReActConfig`（max_iters、并行工具调用、stop_on_reject、structured_output_grace_iters）、`ModelConfig`（回退模型、重试）、`InjectionConfig`（运行时状态注入：当前时间、任务、上下文警告、重复工具失败）、`SummarySchema` 以及 `InviteConfig`。
- [智能体状态与上下文](#2.3) — 说明 `AgentState`、`ToolContext`（activated_groups、read_file_cache、LRU 淘汰）[src/agentscope/state/_state.py:32-45]()、`Task` 模型，以及状态如何在智能体生命周期中传递。涵盖由 token 比例阈值触发的上下文压缩工作流。
- [消息协议与内容块](#2.4) — 记录 `Msg` 结构、所有内容块类型（`TextBlock`、`DataBlock`、`ToolCallBlock`、`ToolResultBlock`、`ThinkingBlock`、`HintBlock`）[src/agentscope/agent/_agent.py:74-90]()、来源类型（`URLSource`、`Base64Source`）、消息角色，以及 `append_event` 累积。
- [中间件系统](#2.5) — 解释 `MiddlewareBase`、钩子点（`on_reply`、`on_reasoning`、`on_acting`、`on_model_call`、`on_system_prompt`、`on_check_permission`、`on_compress_context`）、洋葱模式、`ToolOffloadMiddleware` 和 `ReplyBudgetControlMiddleware`。
- [权限系统](#2.6) — 记录 `PermissionEngine`、`PermissionContext`、`PermissionRule`、`PermissionDecision`（ALLOW/DENY/ASK）、`PermissionMode`（EXPLORE/ACCEPT_EDITS/BYPASS/DONT_ASK），以及如何为 Bash、Write、Read 和其他工具评估权限。
- [流水线、SOP 引擎与 A2A 智能体](#2.7) — 记录流水线抽象（`PipelineProtocol`、`PipelineBase`）、`GoalPipeline`（执行器/验证器循环）、SOP 子系统（`SOP`/`SOPStep` 定义、`SOPEngine`、`SOPRunState`/`SOPPhase`、`VerificationResult`），以及用于 Agent-to-Agent 协议互操作的 `A2AAgent`/`A2AState` [tests/a2a_agent_test.py:18-20]()。

来源：[src/agentscope/agent/_agent.py:36-118]()、[src/agentscope/state/_state.py:32-45]()、[tests/a2a_agent_test.py:18-20]()

---

## 架构与子系统映射

智能体架构将自然语言指令和模型输出与具体的代码子系统连接起来，包括状态管理、配置模式、工具包、中间件拦截和权限评估。

### 图 1：智能体高层组成
```mermaid
graph TB
    subgraph Natural_Language_And_Control_Flow
        UserReq["User Request / Prompt"] --> AgentReply["Agent.reply() / reply_stream()"]
    end

    subgraph Code_Entity_Space_Core_Agent
        Agent["class Agent (src/agentscope/agent/_agent.py)"]
        State["class AgentState (src/agentscope/state/_state.py)"]
        Config["Config Classes (src/agentscope/agent/_config.py)"]
    end

    subgraph Execution_Subsystems
        Toolkit["class Toolkit (src/agentscope/tool/)"]
        Middleware["class MiddlewareBase (src/agentscope/middleware/)"]
        Permission["class PermissionEngine (src/agentscope/permission/)"]
    end

    AgentReply --> Agent
    Agent --> State
    Agent --> Config
    Agent --> Toolkit
    Agent --> Middleware
    Agent --> Permission
```
来源：[src/agentscope/agent/_agent.py:117-195]()、[src/agentscope/agent/_config.py:9-52]()、[src/agentscope/state/__init__.py:4-6]()

### 图 2：ReAct 推理-行动循环到代码的映射
```mermaid
graph TB
    subgraph Natural_Language_Space
        UserPrompt["User Prompt & Task Instructions"] --> LLMReason["LLM Reasoning Phase"]
        LLMReason --> ToolIntent["Tool Execution Intent"]
        ToolOutput --> ToolResult["Natural Language & Data Results"]
    end

    subgraph Code_Entity_Space
        UserPrompt --> AgentReply["Agent.reply_stream() (src/agentscope/agent/_agent.py)"]
        AgentReply --> ModelCall["ChatModelBase._call_api() (src/agentscope/model/)"]
        ModelCall --> ToolkitExec["Toolkit.call_tool() (src/agentscope/tool/)"]
        ToolkitExec --> PermCheck["PermissionEngine.check() (src/agentscope/permission/)"]
        PermCheck --> ToolResult["ToolResponse / ToolChunk (src/agentscope/tool/)"]
    end
```
来源：[src/agentscope/agent/_agent.py:117-135]()、[src/agentscope/tool/_response.py:28-50]()

---

## 子系统概览

### 1. 智能体类与 ReAct 循环
`Agent` 类协调多步 ReAct 推理-行动循环 [src/agentscope/agent/_agent.py:117-118]()。通过 `reply()` 和 `reply_stream()`，它管理模型交互、处理工具调用，并产生实时的智能体事件（`AgentEvent`），例如 `ThinkingBlockStart`、`ToolCallStart` 和 `RequireUserConfirmEvent` [src/agentscope/agent/_agent.py:36-66]()。完整细节请参阅[智能体类与 ReAct 循环](#2.1)。

来源：[src/agentscope/agent/_agent.py:36-66]()、[src/agentscope/agent/_agent.py:117-118]()

### 2. 智能体配置
智能体通过专用的 Pydantic 模型进行配置 [src/agentscope/agent/_config.py:4-52]()：
- `ContextConfig`：管理 token 压缩阈值（`trigger_ratio`、`reserve_ratio`）和摘要模式（`SummarySchema`）[src/agentscope/agent/_config.py:9-64]()。它还包含 `context_buffer_ratio`，用于在即将发生压缩时警告智能体 [src/agentscope/agent/_config.py:66-77]()。
- `ReActConfig`：控制迭代限制和运行时行为 [src/agentscope/agent/_agent.py:178]()。
- `ModelConfig`：定义模型参数和回退设置 [src/agentscope/agent/_agent.py:176]()。
- `InjectionConfig`：管理运行时状态注入，如实际时间和任务列表 [src/agentscope/agent/_agent.py:179]()。

关于详细的配置参数，请参阅[智能体配置](#2.2)。

来源：[src/agentscope/agent/_config.py:9-145]()、[src/agentscope/agent/_agent.py:176-179]()

### 3. 智能体状态与上下文
状态管理由 `AgentState` 及相关上下文容器（`ToolContext`、`TaskContext`、`ReplyContext`）处理 [src/agentscope/state/__init__.py:4-6]()。`ToolContext` 维护已激活的工具组、文件缓存和 LRU 淘汰策略 [src/agentscope/state/_state.py:32-45]()。当 token 使用量超过配置阈值时，上下文压缩工作流会自动触发 [src/agentscope/agent/_config.py:57-60]()。

`ToolContext` 中的 `ReadCacheEntry` [src/agentscope/state/_state.py:23-29]() 存储文件内容、修改时间和大小，以便 `Read`、`Write` 和 `Edit` 等工具高效访问 [tests/builtin_file_cache_test.py:21-23]()。`cache_file` 和 `get_cache` 方法管理此 LRU 缓存，确保正确处理已过期或已删除的文件 [src/agentscope/state/_state.py:90-154]()。详情请参阅[智能体状态与上下文](#2.3)。

来源：[src/agentscope/state/__init__.py:4-6]()、[src/agentscope/state/_state.py:23-45]()、[src/agentscope/state/_state.py:90-154]()、[src/agentscope/agent/_config.py:57-60]()、[tests/builtin_file_cache_test.py:21-23]()

### 4. 消息协议与内容块
对话历史依赖于 `Msg` 抽象和丰富的内容块，包括 `TextBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`、`DataBlock`（含 `URLSource` 和 `Base64Source`）以及 `HintBlock` [src/agentscope/agent/_agent.py:74-90]()。这些内容块允许对模型思考、工具输入和多模态数据进行细粒度跟踪。`_json_loads_with_repair` 工具函数 [src/agentscope/_utils/_common.py:33]() 用于稳健地解析和修复工具调用的 JSON 参数，确保类型与工具的模式一致 [tests/tool_argument_repair_test.py:61-80]()。详情请参阅[消息协议与内容块](#2.4)。

来源：[src/agentscope/agent/_agent.py:74-90]()、[src/agentscope/_utils/_common.py:33]()

### 5. 中间件系统
中间件架构（`MiddlewareBase`）使用洋葱模式包装智能体执行钩子（`on_reply`、`on_reasoning`、`on_acting`、`on_model_call`、`on_system_prompt`、`on_check_permission`、`on_compress_context`）。内置中间件包括上下文卸载和回复预算控制。中间件可以拦截和修改事件，甚至可以吞掉 `ReplyEndEvent`，以在单次回复中强制进行额外的推理轮次 [tests/middleware_test.py:125-147]()。详情请参阅[中间件系统](#2.5)。

来源：[src/agentscope/middleware/_base.py:13-53]()、[tests/middleware_test.py:125-147]()

### 6. 权限系统
安全与保障通过 `PermissionEngine` 强制执行，它根据 `PermissionContext` 评估 `PermissionRule` 对象，在各种权限模式下产生 `PermissionDecision` 结果（ALLOW、DENY、ASK）[src/agentscope/agent/_agent.py:99-104]()。详情请参阅[权限系统](#2.6)。

来源：[src/agentscope/agent/_agent.py:99-104]()

### 7. 流水线、SOP 引擎与 A2A 智能体
高级工作流使用执行流水线（`PipelineProtocol`、`PipelineBase`，以及用于执行器-验证器循环的 `GoalPipeline`）、SOP 子系统（`SOPEngine`），以及用于 Agent-to-Agent 协议互操作的 `A2AAgent` [tests/a2a_agent_test.py:18-20]()。详情请参阅[流水线、SOP 引擎与 A2A 智能体](#2.7)。

来源：[tests/a2a_agent_test.py:18-20]()

---
