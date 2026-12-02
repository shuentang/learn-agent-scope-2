# 人机协同（HITL）与外部执行

本文详细介绍 AgentScope 2.0 的人机协同（HITL）与外部执行架构。内容涵盖通过 `RequireUserConfirmEvent`（`REQUIRE_USER_CONFIRM`）实现的基于权限的中断、`RequireExternalExecutionEvent` 协议、`CustomEvent` 和 `HintBlockEvent` 等带外通知事件、由 `UserInterruptEvent` 驱动的中断/恢复模式，以及 `ConfirmCard` 流程。

Sources: [src/agentscope/event/_event.py:25-67](), [tests/hitl_user_confirmation_test.py:29-103](), [tests/agent_interrupt_test.py:20-42]()

---

## 概述

AgentScope 2.0 在智能体核心推理-行动（`ReAct`）执行循环内实现了有状态的中断与恢复模式。该架构允许 `Agent` 实例 [tests/agent_basic_test.py:109]() 在遇到敏感操作或外部依赖时暂停执行，通过 `reply_stream()` 产出结构化事件流，并在收到用户授权或外部任务完成后恢复。

主要触发条件包括：
1. **权限决策（`PermissionBehavior.ASK`）**：通过 `PermissionEngine` 评估，产出一个 `RequireUserConfirmEvent` [src/agentscope/event/_event.py:59]()。
2. **外部执行（`is_external_tool = True`）**：在工具上配置 [tests/agent_basic_test.py:43]()，当执行必须在本地 Python 运行时之外进行时，产出一个 `RequireExternalExecutionEvent` [src/agentscope/event/_event.py:60]()。

Sources: [tests/agent_basic_test.py:43](), [tests/agent_basic_test.py:109](), [src/agentscope/event/_event.py:59-60]()

---

## 基于权限的确认（`REQUIRE_USER_CONFIRM`）

当智能体调用工具时，`PermissionEngine` 会对照活动的 `PermissionContext` [tests/agent_basic_test.py:18]() 检查该工具调用。如果规则返回 `PermissionBehavior.ASK`，智能体暂停执行并产出一个 `RequireUserConfirmEvent` [src/agentscope/event/_event.py:59]()。应用层以一个携带 `ConfirmResult` 响应的 `UserConfirmResultEvent` [src/agentscope/event/_event.py:62]() 作出应答，随后 ReAct 循环恢复。

### 确认数据流与代码实体映射

下图将系统概念映射到用户确认过程中涉及的具体代码实体。

标题："用户确认系统映射"

```mermaid
graph TD
    Agent["Agent._run_react_loop()"] --> PermEngine["PermissionEngine.check_permission()"]
    PermEngine -->|"Returns PermissionBehavior.ASK"| ReqEvent["RequireUserConfirmEvent"]
    ReqEvent -->|"Yields via reply_stream()"| ConfirmCard["ConfirmCard.tsx"]
    ConfirmCard -->|"Triggers User Action"| UserAction["User Click ALLOW or DENY"]
    UserAction -->|"Sends"| ResEvent["UserConfirmResultEvent"]
    ResEvent -->|"Resumes Execution"| Agent
    Agent -->|"Executes if allowed"| Tool["ToolBase.__call__()"]
```

Sources: [tests/agent_basic_test.py:18](), [src/agentscope/event/_event.py:59](), [src/agentscope/event/_event.py:62](), [tests/hitl_user_confirmation_test.py:52-56]()

---

## 外部工具执行（`REQUIRE_EXTERNAL_EXECUTION`）

配置了 `is_external_tool = True` 的工具 [tests/agent_basic_test.py:43]() 不会通过 `Toolkit.call_tool()` 在本地执行。相反，智能体发出一个 `RequireExternalExecutionEvent` [src/agentscope/event/_event.py:60]()，序列化 `ToolCallBlock` [src/agentscope/message/_base.py:16]()，并暂停，直到外部执行器产出 `ExternalExecutionResultEvent` [src/agentscope/event/_event.py:64]()。

### 外部执行时序与代码映射

标题："外部执行时序映射"

```mermaid
sequenceDiagram
    participant Agent as "Agent._run_react_loop()"
    participant Stream as "AgentEvent Stream"
    participant Executor as "External Executor"

    Agent->>Stream: "RequireExternalExecutionEvent(tool_calls)"
    Note over Agent: "Loop Paused (Waiting for Result)"
    Executor->>Executor: "Execute Tool externally via ToolBase"
    Executor->>Agent: "ExternalExecutionResultEvent(tool_call_id, result)"
    Note over Agent: "Loop Resumed"
    Agent->>Agent: "Appends ToolResultBlock and continues ReAct"
```

Sources: [tests/agent_basic_test.py:43](), [src/agentscope/event/_event.py:60](), [src/agentscope/event/_event.py:64](), [src/agentscope/message/_base.py:16]()

---

## 通知与收件箱事件（`CustomEvent` 和 `HintBlockEvent`）

AgentScope 通过专用事件类型，支持在同步模型调用循环之外进行异步事件注入：
* **`CustomEvent`**：封装自定义应用元数据、会话更新或多智能体消息传递事件 [src/agentscope/event/_event.py:66]()。
* **`HintBlockEvent`**：包装一个 `HintBlock` [src/agentscope/message/_base.py:12]()，在下一步推理之前将系统级指令、指导或收件箱提醒直接注入智能体上下文或事件流 [src/agentscope/event/_event.py:46]()。

Sources: [src/agentscope/event/_event.py:46](), [src/agentscope/event/_event.py:66](), [src/agentscope/message/_base.py:12]()

---

## 中断/恢复模式与取消

智能体执行状态在中断边界之间得以保留，以支持优雅恢复或取消：
* **`UserInterruptEvent`**：传递给已停驻或等待中的回复，以中止待处理的 HITL 工具调用，而不再执行进一步的推理-行动迭代 [src/agentscope/event/_event.py:63](), [tests/agent_interrupt_test.py:9-13]()。
* **`ReplyFinishedReason.INTERRUPTED`**：当活动任务通过 `task.cancel()` 在执行中途被取消时，智能体会将所有待处理的工具调用终结为 `INTERRUPTED` 结果状态，并以 `ReplyFinishedReason.INTERRUPTED` 终止回复流 [src/agentscope/event/_event.py:107](), [tests/agent_interrupt_test.py:5-8]()。
* **并发（`is_concurrency_safe`）**：标记为 `is_concurrency_safe = True` 的工具可在单次 ReAct 迭代中处理多个并行的外部执行或确认 [tests/agent_basic_test.py:78](), [src/agentscope/tool/_base.py:109]()。

Sources: [src/agentscope/event/_event.py:63](), [src/agentscope/event/_event.py:107](), [src/agentscope/tool/_base.py:109](), [tests/agent_basic_test.py:78](), [tests/agent_interrupt_test.py:5-13]()

---

## UI 组件与渲染器（`ConfirmCard`）

在 Web UI 配套应用中，`REQUIRE_USER_CONFIRM` 事件使用 `ConfirmCard` 组件渲染，以呈现工具参数和授权选项 [tests/hitl_user_confirmation_test.py:52-56]()。

### ConfirmCard 决策操作
`ConfirmCard` 渲染的按钮映射到三种决策行为：
1. **`ALLOW`**：允许当前执行实例继续。
2. **`DENY`**：拒绝该工具调用；智能体收到一个中断错误结果 [tests/agent_interrupt_test.py:210-225]()。
3. **`ALLOW_ALWAYS`**：在 `PermissionEngine` 中为该工具模式注册一条永久规则，允许当前及未来的调用。

### 团队 HITL 投影（`SubagentHitlCard`）
在多智能体团队中，由工作智能体发起的 HITL 请求通过 `SubagentHitlCard` 投影到团队负责人的会话上。该包装组件承载一个或多个 `ConfirmCard` 实例，并通过头部指示是哪个子智能体请求了授权。

Sources: [tests/agent_interrupt_test.py:210-225](), [tests/hitl_user_confirmation_test.py:52-56]()

---
