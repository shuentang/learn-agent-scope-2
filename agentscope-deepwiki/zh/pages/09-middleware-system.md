# 中间件系统

## 目的与范围

本页提供 AgentScope 2.0 中间件系统的完整技术文档。中间件架构提供了一套结构化的拦截机制，可在智能体的整个生命周期中修改、扩展并观察智能体行为，而无需改动核心类 [src/agentscope/middleware/_base.py:13-53]()。你将了解 `MiddlewareBase`、七个钩子点（`on_reply`、`on_reasoning`、`on_acting`、`on_model_call`、`on_system_prompt`、`on_check_permission` 和 `on_compress_context`）[src/agentscope/middleware/_base.py:16-28]()、洋葱与转换器两种执行模式 [src/agentscope/middleware/_base.py:19-28]()，以及诸如 `ReplyBudgetControlMiddleware` [src/agentscope/middleware/_budget.py:21-70]() 和 `ToolOffloadMiddleware` [src/agentscope/middleware/_base.py:124-168]() 的具体实现。

来源：[src/agentscope/middleware/_base.py:1-53]()、[src/agentscope/middleware/_budget.py:21-70]()

---

## MiddlewareBase 与钩子点

所有自定义与内置中间件都继承自 `MiddlewareBase` [src/agentscope/middleware/_base.py:13-66]()。基类定义了子类可以选择性重写的方法签名。运行时检查方法 `is_implemented()` 会检测子类中重写了哪些钩子方法，从而避免为未使用的钩子带来不必要的执行开销 [src/agentscope/middleware/_base.py:55-66]()。

系统提供七个执行钩子点，分为两种架构模式 [src/agentscope/middleware/_base.py:16-28]()：

| 钩子点 | 描述 | 模式 | 代码引用 |
|------------|-------------|---------|----------------|
| `on_reply` | 拦截整个回复循环，从输入消息到最终响应生成。允许吞掉完成事件，以强制进入后续推理轮次。 | 洋葱 | [src/agentscope/middleware/_base.py:68-95]() |
| `on_reasoning` | 在选定工具或触发模型生成之前，拦截推理/思考生成阶段。 | 洋葱 | [src/agentscope/middleware/_base.py:101-123]() |
| `on_acting` | 拦截单个工具的执行。**仅**包装纯 I/O 执行层（`toolkit.call_tool`），以确保卸载期间的状态安全。 | 洋葱 | [src/agentscope/middleware/_base.py:124-168]() |
| `on_check_permission` | 在 schema 校验之后、决策消费之前，拦截对某个工具调用的权限检查。 | 洋葱 | [src/agentscope/middleware/_base.py:170-179]() |
| `on_model_call` | 拦截原始模型 API 调用，可访问模型请求、响应或流式块。 | 洋葱 | [src/agentscope/middleware/_base.py:13-53]() |
| `on_compress_context`| 拦截由 token 阈值触发的上下文压缩例程。 | 洋葱 | [src/agentscope/middleware/_base.py:13-53]() |
| `on_system_prompt` | 顺序流水线，动态变换系统提示词字符串。 | 转换器 | [src/agentscope/middleware/_base.py:27-29]() |

来源：[src/agentscope/middleware/_base.py:13-233]()

---

## 架构模式：洋葱与转换器

中间件系统采用两种主要的组合模式：

### 1. 洋葱模式（异步装饰器）
对于 `on_reply`、`on_reasoning`、`on_acting`、`on_check_permission`、`on_model_call` 和 `on_compress_context` 等钩子，中间件以洋葱模式包装执行 [src/agentscope/middleware/_base.py:19-26]()。每个中间件都会收到一个 `next_handler` 可调用对象 [src/agentscope/middleware/_base.py:72]()，它调用该对象并从中 `yields`（或 await）。执行在预处理阶段由外向内流动，抵达核心方法，随后在事件或返回值被回传时由内向外流动。

### 2. 转换器模式（顺序流水线）
对于 `on_system_prompt`，中间件构成严格的顺序流水线，每个中间件依次修改系统提示词字符串，并将累积结果继续向前传递 [src/agentscope/middleware/_base.py:27-29]()。

### 图：中间件执行流与代码实体关联
```mermaid
sequenceDiagram
    participant Agent as "Agent.reply_stream()"
    participant OuterMW as "MiddlewareBase (Outer)"
    participant InnerMW as "MiddlewareBase (Inner)"
    participant Core as "Agent._reasoning_impl()"

    Agent->>OuterMW: "on_reasoning(agent, input_kwargs, next_handler)"
    activate OuterMW
    Note over OuterMW: "Pre-reasoning interception"
    OuterMW->>InnerMW: "next_handler()"
    activate InnerMW
    Note over InnerMW: "Pre-reasoning interception"
    InnerMW->>Core: "next_handler()"
    activate Core
    Core-->>InnerMW: "yield AgentEvent"
    deactivate Core
    InnerMW-->>OuterMW: "yield AgentEvent"
    deactivate InnerMW
    Note over OuterMW: "Post-reasoning processing"
    OuterMW-->>Agent: "yield AgentEvent"
    deactivate OuterMW
```
来源：[src/agentscope/middleware/_base.py:13-233]()

---

## 内置中间件

### ReplyBudgetControlMiddleware
`ReplyBudgetControlMiddleware` 为每次回复强制执行加权 token 预算 [src/agentscope/middleware/_budget.py:21-70]()。
*   **状态管理**：它跟踪一次回复内跨多次模型调用的累计 token 用量，并将状态存储在 `agent.state.middle_context` 中，以中间件 key 和 `reply_id` 为键 [src/agentscope/middleware/_budget.py:21-70]()。这确保了在 human-in-the-loop（HITL）中断后仍能保持状态。
*   **强制执行**：当加权成本超过 `token_budget` 时，中间件会向上下文注入一个 `HintBlock`，并将 `tool_choice` 覆盖为 `ToolChoice(mode="none")`，强制智能体收尾而不再调用其他工具 [src/agentscope/middleware/_budget.py:21-70]()。

来源：[src/agentscope/middleware/_budget.py:21-199]()

### ToolOffloadMiddleware
`ToolOffloadMiddleware` 在服务层架构中处理异步工具执行卸载。
*   **机制**：它拦截 `on_acting` [src/agentscope/middleware/_base.py:124-168]()，以判断某个工具调用是否应被卸载到后台任务管理器。
*   **安全边界**：由于 `on_acting` **仅**包装纯 I/O 执行层（`toolkit.call_tool`），它与权限检查和上下文变更完全解耦，从而使后台卸载免受竞态条件影响（注入状态的工具除外）[src/agentscope/middleware/_base.py:130-146]()。

来源：[src/agentscope/middleware/_base.py:124-168]()、[src/agentscope/middleware/_budget.py:21-70]()

---

## 中间件装配与生命周期接线

当 `Agent` 实例初始化时，它会处理传入的 `middlewares` 列表。借助 `is_implemented()` [src/agentscope/middleware/_base.py:55-66]()，它将每个中间件注册到专门的内部钩子队列中（例如 `_reply_middlewares`、`_reasoning_middlewares`、`_acting_middlewares`）。

### 图：类结构与组件关联
```mermaid
classDiagram
    class MiddlewareBase {
        +is_implemented(hook_name: str) bool
        +on_reply(agent, input_kwargs, next_handler) AsyncGenerator
        +on_reasoning(agent, input_kwargs, next_handler) AsyncGenerator
        +on_acting(agent, input_kwargs, next_handler) AsyncGenerator
        +on_model_call(agent, input_kwargs, next_handler) AsyncGenerator
        +on_system_prompt(agent, prompt: str) str
        +on_check_permission(agent, input_kwargs, next_handler) PermissionDecision
        +on_compress_context(agent, input_kwargs, next_handler) AsyncGenerator
    }

    class ReplyBudgetControlMiddleware {
        +token_budget: float
        +on_reply(agent, input_kwargs, next_handler)
        +on_reasoning(agent, input_kwargs, next_handler)
    }

    class ToolOffloadMiddleware {
        +on_acting(agent, input_kwargs, next_handler)
    }

    class Agent {
        -_reply_middlewares: list
        -_reasoning_middlewares: list
        -_acting_middlewares: list
        +reply_stream(inputs) AsyncGenerator
        -_reasoning_impl()
    }

    class AgentState {
        +middle_context: dict
        +session_id: str
    }

    MiddlewareBase <|-- ReplyBudgetControlMiddleware : "inherits"
    MiddlewareBase <|-- ToolOffloadMiddleware : "inherits"
    Agent "1" *-- "many" MiddlewareBase : "registers via is_implemented()"
    Agent "1" *-- "1" AgentState : "stores middleware state"
```
来源：[src/agentscope/middleware/_base.py:13-66]()、[src/agentscope/middleware/_budget.py:21-70]()

---
