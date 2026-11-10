# 智能体类与 ReAct 循环

## 目的与范围

本页面提供关于统一 `Agent` 类架构（`[src/agentscope/agent/_agent.py:117-197]`）、其构造函数参数、配置模型（`[src/agentscope/agent/_config.py:51-165]`）、状态与工具上下文、通过 `reply()` 与 `reply_stream()` 执行的推理-行动（ReAct）循环，以及事件驱动的 `AgentEvent` 流（`[src/agentscope/event/_event.py:25-68]`）的完整技术细节。

来源：`[src/agentscope/agent/_agent.py:117-197]`、`[src/agentscope/agent/_config.py:51-165]`

---

## 智能体类架构

`Agent` 类集成了模型推理、通过 `Toolkit` 进行的工具执行、通过 `PermissionEngine` 进行的权限控制（`[src/agentscope/agent/_agent.py:193-195]`），以及通过 `AgentState` 进行的状态管理（`[src/agentscope/agent/_agent.py:174-175]`）。

### 构造函数参数

智能体构造函数（`[src/agentscope/agent/_agent.py:121-135]`）接受以下配置参数：

| 参数 | 类型 | 描述 |
| :--- | :--- | :--- |
| `name` | `str` | 唯一的智能体标识符（`[src/agentscope/agent/_agent.py:172-172]`）。 |
| `system_prompt` | `str` | 智能体行为的基础指令（`[src/agentscope/agent/_agent.py:173-173]`）。 |
| `model` | `ChatModelBase` | 用于生成内容的聊天模型/LLM 实例（`[src/agentscope/agent/_agent.py:174-174]`）。 |
| `toolkit` | `Toolkit \| None` | 包含函数、MCP 和技能的工具集合（`[src/agentscope/agent/_agent.py:202-202]`）。 |
| `middlewares` | `list[MiddlewareBase] \| None` | 修改智能体执行钩子的拦截器（`[src/agentscope/agent/_agent.py:127-127]`）。 |
| `state` | `AgentState \| None` | 持久化的对话记忆以及工具/权限状态（`[src/agentscope/agent/_agent.py:175-175]`）。 |
| `offloader` | `Offloader \| None` | 用于后台持久化的上下文卸载器（`[src/agentscope/agent/_agent.py:197-197]`）。 |
| `model_config` | `ModelConfig \| None` | 回退模型和重试配置（`[src/agentscope/agent/_agent.py:177-177]`）。 |
| `context_config` | `ContextConfig \| None` | 上下文与工具结果压缩的设置（`[src/agentscope/agent/_agent.py:178-178]`）。 |
| `react_config` | `ReActConfig \| None` | 推理-行动循环执行边界的设置（`[src/agentscope/agent/_agent.py:179-179]`）。 |
| `injection_config` | `InjectionConfig \| None` | 运行时状态与上下文注入策略（`[src/agentscope/agent/_agent.py:180-180]`）。 |

来源：`[src/agentscope/agent/_agent.py:121-197]`、`[src/agentscope/agent/_config.py:51-165]`

### 智能体实体与逻辑映射

此图将高层智能体架构概念映射到代码库中具体的代码实体，在自然语言空间与代码实体空间之间架起桥梁。

标题："Agent Entity and Logic Map"
```mermaid
graph TD
    subgraph "Code Entity Space"
        Agent["Agent(src/agentscope/agent/_agent.py)"]
        AgentState["AgentState(src/agentscope/state/_state.py)"]
        PermissionEngine["PermissionEngine(src/agentscope/permission/_engine.py)"]
        Toolkit["Toolkit(src/agentscope/tool/_toolkit.py)"]
        ReActConfig["ReActConfig(src/agentscope/agent/_config.py)"]
        ChatModelBase["ChatModelBase(src/agentscope/model/_base.py)"]
    end

    subgraph "Natural Language Space"
        AgentConcept["Autonomous Agent"]
        MemoryConcept["Conversation History and State"]
        PermissionConcept["Tool Permissions and HITL"]
        ToolConcept["Available Tools and MCPs"]
        LoopConcept["ReAct Reasoning Loop"]
    end

    AgentConcept --> Agent
    MemoryConcept --> AgentState
    PermissionConcept --> PermissionEngine
    ToolConcept --> Toolkit
    LoopConcept --> Agent

    Agent --> AgentState
    Agent --> PermissionEngine
    Agent --> Toolkit
    Agent --> ReActConfig
    Agent --> ChatModelBase
```

来源：`[src/agentscope/agent/_agent.py:118-197]`、`[src/agentscope/agent/_config.py:51-165]`

---

## ReAct 推理-行动循环与 `reply_stream()`

`Agent` 的执行周期遵循 ReAct（推理与行动）循环，通过 `reply()` 调用或通过 `reply_stream()` 流式执行。

### 执行流程

1.  **输入接收**：传入的消息（`Msg`）或控制事件被追加到 `self.state.context`。
2.  **运行时状态注入**：基于 `InjectionConfig` 注入实际时间、活动任务和上下文边界（`[src/agentscope/agent/_agent.py:180-180]`）。
3.  **上下文检查与压缩**：将 token 计数与 `ContextConfig` 阈值进行比较，触发上下文摘要或截断（`[src/agentscope/agent/_config.py:57-65]`）。
4.  **模型推理阶段**：调用底层 LLM 提供方（`ChatModelBase`），流式输出推理块（`ThinkingBlock`）、文本块（`TextBlock`）和工具调用块（`ToolCallBlock`）（`[src/agentscope/message/_base.py:70-91]`）。
5.  **工具执行与权限验证**：通过 `Toolkit` 处理工具调用，经由 `PermissionEngine` 验证操作（`[src/agentscope/agent/_agent.py:193-195]`），并处理人机协同确认或外部执行中断。
6.  **迭代控制**：循环直到模型完成或超过 `max_iters`，此时抛出 `ExceedMaxItersEvent`（`[src/agentscope/event/_event.py:57-58]`）。

标题："ReAct Loop Sequence"
```mermaid
sequenceDiagram
    participant Agent as "Agent(src/agentscope/agent/_agent.py)"
    participant Model as "ChatModelBase"
    participant Toolkit as "Toolkit"
    participant AgentState as "AgentState"

    loop "ReAct Loop (max_iters)"
        Agent->>Model: "generate_response(context)"
        Model-->>Agent: "ThinkingBlock and ToolCallBlocks"
        Agent->>AgentState: "Append AssistantMsg"

        rect transparent
            Note right of Agent: "Acting Phase"
            Agent->>Toolkit: "call_tool(tool_calls)"
            Toolkit-->>Agent: "ToolResultBlocks"
        end

        Agent->>AgentState: "Append ToolResultBlocks to context"
    end
    Agent->>Agent: "Generate Final Text Response"
```

来源：`[src/agentscope/agent/_agent.py:118-197]`、`[src/agentscope/agent/_config.py:51-165]`、`[src/agentscope/event/_event.py:25-68]`

### ReAct 循环到代码空间的映射

此图将 ReAct 循环的自然语言执行阶段映射到实现它们的代码方法和事件结构。

标题："ReAct Execution to Code Entity Mapping"
```mermaid
graph TD
    subgraph "Code Entity Space"
        ReplyMethod["Agent.reply_stream()(src/agentscope/agent/_agent.py)"]
        EventStream["AgentEventStream(src/agentscope/event/_event.py)"]
        ModelCall["ChatModelBase._call_api()(src/agentscope/model/_base.py)"]
        ToolExecution["Toolkit.call_tool()(src/agentscope/tool/_toolkit.py)"]
        StateManagement["AgentState(src/agentscope/state/_state.py)"]
    end

    subgraph "Natural Language Space"
        NLInput["Receive User Message"]
        NLReason["Model Reasoning & Generation"]
        NLAct["Tool Execution & Verification"]
        NLEventEmit["Emit Execution Events"]
    end

    NLInput --> ReplyMethod
    NLReason --> ModelCall
    NLAct --> ToolExecution
    NLEventEmit --> EventStream

    ReplyMethod --> StateManagement
    ModelCall --> EventStream
    ToolExecution --> EventStream
```

来源：`[src/agentscope/agent/_agent.py:118-197]`、`[src/agentscope/event/_event.py:25-68]`

---

## 流式传输与 AgentEvents

`reply_stream()` 暴露一个异步生成器，产出类型为 `AgentEvent` 或 `Msg` 的条目（`[src/agentscope/middleware/_base.py:68-95]`）。这种事件驱动模型将内部执行步骤与下游显示渲染器和 API 解耦。

### 事件架构与代码空间映射

此图将事件流式传输实体映射到 `[src/agentscope/event/_event.py:25-82]` 中的底层实现类。

标题："Agent Event Hierarchy"
```mermaid
classDiagram
    class EventType {
        <<enumeration>>
        REPLY_START
        MODEL_CALL_START
        TEXT_BLOCK_DELTA
        TOOL_CALL_START
        TOOL_RESULT_END
        HINT_BLOCK
        CUSTOM
    }

    class EventBase {
        +str id
        +str created_at
        +dict metadata
    }

    EventBase <|-- ReplyStartEvent
    EventBase <|-- TextBlockDeltaEvent
    EventBase <|-- ToolCallStartEvent
    EventBase <|-- HintBlockEvent
    EventBase <|-- CustomEvent
```

来源：`[src/agentscope/event/_event.py:25-68]`、`[src/agentscope/event/_event.py:69-82]`

### 关键事件类型

`EventType` 枚举（`[src/agentscope/event/_event.py:25-68]`）定义了智能体执行期间发出的完整状态集合：

| 事件类别 | 枚举值 | 描述 |
| :--- | :--- | :--- |
| **生命周期** | `REPLY_START`、`REPLY_END` | 单次回复轮次的边界（`[src/agentscope/event/_event.py:28-30]`）。 |
| **模型交互** | `MODEL_CALL_START`、`MODEL_CALL_END` | 跟踪 LLM 调用、延迟和 token 指标（`[src/agentscope/event/_event.py:31-33]`）。 |
| **内容流** | `TEXT_BLOCK_*`、`THINKING_BLOCK_*`、`DATA_BLOCK_*` | 文本、推理和多模态载荷的增量变化（`[src/agentscope/event/_event.py:34-47]`）。 |
| **工具执行** | `TOOL_CALL_*`、`TOOL_RESULT_*` | 工具调用与执行结果的生命周期和增量输出（`[src/agentscope/event/_event.py:48-56]`）。 |
| **人机协同与控制** | `REQUIRE_USER_CONFIRM`、`REQUIRE_EXTERNAL_EXECUTION`、`USER_CONFIRM_RESULT`、`USER_INTERRUPT` | 人机协同与外部执行的中断及响应（`[src/agentscope/event/_event.py:59-64]`）。 |
| **专用** | `HINT_BLOCK`、`CUSTOM`、`EXCEED_MAX_ITERS` | 注入的系统提示（`HintBlockEvent`）、用户定义的自定义事件（`CustomEvent`）和限制（`[src/agentscope/event/_event.py:46-67]`）。 |

来源：`[src/agentscope/event/_event.py:25-68]`、`[src/agentscope/event/_event.py:69-126]`

---
