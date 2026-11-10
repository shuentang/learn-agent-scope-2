# 流水线、SOP 引擎与 A2A 智能体

本页记录 AgentScope 的固定逻辑工作流与互操作层：流水线抽象（`PipelineProtocol`）、`GoalPipeline`（执行器/验证器循环）、`TeamPipeline`（领导者-工作者多智能体委派）、SOP 子系统（`SOP`/`SOPStep` 定义、`SOPEngine`、`SOPRunState`/`SOPPhase`），以及用于 Agent-to-Agent 协议互操作的 `A2AAgent`/`A2AAgentState`。

---

## 1. 流水线抽象与协议

AgentScope 的流水线围绕智能体提供确定性的、多层次的编排。为确保无缝的可替换性，流水线的各种实现遵循 `PipelineProtocol`，并与独立的 `Agent` 类的核心接口（`reply_stream()`、`reply()` 和 `observe()`）保持一致。

`PipelineProtocol` 定义了结构化契约，使任何复合多智能体工作流都能直接接入控制台、路由器以及更高层的执行循环，而无需改动客户端代码。

### 自然语言到代码实体空间：流水线编排
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserQueryInputMsg["UserQueryInputMessage"] --> PipelineExecutionController["PipelineExecutionController"]
        PipelineExecutionController --> ExecutorAgentStep["ExecutorAgentWorkingStep"]
        ExecutorAgentStep --> VerifierAgentEvaluation["VerifierAgentEvaluation"]
        VerifierAgentEvaluation --> UnifiedEventStreamOutput["UnifiedEventStreamOutput"]
    end
    subgraph "CodeEntitySpace"
        UserMsg["UserMsg"] --> PipelineProtocol["PipelineProtocol"]
        PipelineProtocol --> GoalPipeline["GoalPipeline"]
        GoalPipeline --> Agent["Agent"]
        GoalPipeline --> AgentEvent["AgentEvent"]
    end
```
*图 1：流水线编排的自然语言到代码实体空间映射。*

来源：`[src/agentscope/pipeline/_base.py:1-32]()`、`[src/agentscope/pipeline/_goal_pipeline.py:1-60]()`

---

## 2. GoalPipeline 与验证循环

`GoalPipeline` 实现了一种迭代式的执行器-验证器模式。它驱动执行智能体朝着目标推进，同时将输出经由验证智能体进行路由，并安全地管理重试、迭代上限以及人机协同（HITL）暂停状态 `[src/agentscope/pipeline/_goal_pipeline.py:55-90]()`。

### 执行器-验证器架构
该流水线协调两个主要角色：
1. **执行器（Executor）**：生成内容、调用工具或求解子任务。
2. **验证器（Verifier）**：对照既定目标评估执行器的输出，返回结构化报告。

内部循环依赖与流水线一同定义的两个私有 schema 类：
- `_ExecutionReport`：捕获执行器步骤的输出产物、工具状态和状态标志 `[src/agentscope/pipeline/_goal_pipeline.py:22-31]()`。
- `_VerificationResult`：持有验证器返回的评估结果、错误描述以及通过/失败布尔标志 `[src/agentscope/pipeline/_goal_pipeline.py:34-52]()`。

### 迭代控制与 HITL 安全性
`GoalPipeline` 接受配置参数 `max_iters` 与 `max_retries`，以防止在顽固的推理路径中陷入无限循环 `[src/agentscope/pipeline/_goal_pipeline.py:59-90]()`。迭代跟踪是状态感知且 HITL 安全的：若某个执行或验证步骤因等待用户确认（`RequireUserConfirmEvent`）而暂停，迭代计数会在恢复的轮次之间正确地挂起，从而避免过早的超时错误 `[src/agentscope/pipeline/_goal_pipeline.py:93-170]()`。

### GoalPipeline 执行循环
```mermaid
graph TD
    GoalPipelineReplyStream["GoalPipeline.reply_stream()"] --> RunExecutorAgent["Run Executor Agent"]
    RunExecutorAgent --> RunVerifierAgent["Run Verifier Agent"]
    RunVerifierAgent --> IsVerifiedSuccessfully["Is Verified Successfully?"]
    IsVerifiedSuccessfully -->|"No (Retry Budget Left)"| IncrementCounter["Increment Iteration / Retry Counter"]
    IncrementCounter --> RunExecutorAgent
    IsVerifiedSuccessfully -->|"No (Budget Exhausted)"| EmitErrorState["Emit Error / Fail State"]
    IsVerifiedSuccessfully -->|"Yes"| CompletePipelineReply["Complete Pipeline Reply"]
```
*图 2：GoalPipeline 执行-验证迭代控制循环。*

来源：`[src/agentscope/pipeline/_goal_pipeline.py:22-189]()`

---

## 3. TeamPipeline 与多智能体委派

`TeamPipeline` 实现了领导者-工作者委派模型，其中领导者智能体通过动态工具调用将任务分配给专门化的团队成员 `[src/agentscope/pipeline/_team_pipeline.py:110-128]()`。

### 团队结构（`TeamMember`、`_TeamAssign`）
- `TeamMember`：将一个底层 `Agent` 与一段描述性字符串关联起来，该字符串定义其专长以及应在何时被调用 `[src/agentscope/pipeline/_team_pipeline.py:37-49]()`。
- `_TeamAssign`：暴露给领导者的一个内部外部工具。其输入 schema 会动态枚举已注册的团队成员，并期望一个 `member` 名称与一个 `prompt` 字符串 `[src/agentscope/pipeline/_team_pipeline.py:51-100]()`。

### 执行与并发模型
当领导者调用 `TeamAssign` 时，流水线会在其自身隔离的上下文中执行目标成员智能体。成员的中间步骤对领导者保持隐藏；仅其最终回复作为工具结果返回。同一轮次中分配的成员会并发执行，但针对同一成员的多个分配会按调用顺序串行执行 `[src/agentscope/pipeline/_team_pipeline.py:110-186]()`。

来源：`[src/agentscope/pipeline/_team_pipeline.py:37-186]()`

---

## 4. SOP 子系统与 SOPEngine

标准作业流程（SOP）子系统提供了一种确定性机制，用于执行固定的里程碑或步骤序列（`SOPStep`），其中每个步骤都强制执行既定目标、执行规则与验证循环 `[src/agentscope/sop/_schema.py:1-204]()`、`[src/agentscope/sop/_engine.py:24-30]()`。

### SOP 定义（`SOP`、`SOPStep`、`SOPStepBase`）
- `SOP`：持有一组 `SOPStep` 实例、一个名称和一个描述 `[src/agentscope/sop/_schema.py:1-25]()`。
- `SOPStepBase` / `SOPStep`：定义一个里程碑，包含 `subject`、`description` 和 `max_attempts`。在标准 `SOPStep` 中，由执行器智能体完成工作，并由可选的验证器智能体依据结构化标准评估结果 `[src/agentscope/sop/_schema.py:65-204]()`。

### 执行引擎（`SOPEngine`）
`SOPEngine` 顺序遍历各个步骤。它管理运行状态（`SOPRunState`）、转换执行阶段（`SOPPhase`）、通过交接块（`_handover`）处理相邻步骤之间的交接，并在中断或 HITL 事件之间保留进度 `[src/agentscope/sop/_engine.py:24-174]()`。

### 自然语言到代码实体空间：SOP 子系统
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserTaskInputMsg["UserTaskInputMessage"] --> SOPEngineRunner["SOPEngineRunner"]
        SOPEngineRunner --> SOPStepExecutionPhase["SOPStepExecutionPhase"]
        SOPStepExecutionPhase --> StepHandoverPayload["StepHandoverPayload"]
        StepHandoverPayload --> NextSOPStepExecution["NextSOPStepExecution"]
    end
    subgraph "CodeEntitySpace"
        UserMsg["UserMsg"] --> SOPEngine["SOPEngine"]
        SOPEngine --> SOPStep["SOPStep"]
        SOPStep --> AgentLike["AgentLike"]
        SOPStep --> SOPRunState["SOPRunState"]
    end
```
*图 3：SOP 执行子系统的自然语言到代码实体空间映射。*

来源：`[src/agentscope/sop/_schema.py:1-204]()`、`[src/agentscope/sop/_engine.py:24-174]()`

---

## 5. Agent-to-Agent（A2A）协议互操作

`A2AAgent` 与 `A2AAgentState` 提供了实现 A2A 1.0 规范的有状态客户端适配器。这使本地 AgentScope 应用能够与远程的、兼容 A2A 的智能体服务器无缝交互 `[src/agentscope/agent/_a2a_agent.py:189-207]()`、`[src/agentscope/state/_a2a_state.py:1-23]()`。

### `A2AAgent` 与内容流映射
`A2AAgent` 有意避免继承基类 `Agent`。本地 `Agent` 管理自己的模型、工具包、工作区和提示词循环，而 `A2AAgent` 将推理委托给远程服务器。它仅在 `A2AAgentState` 中跟踪会话上下文（`context_id`）和任务延续标记（`task_id`）`[src/agentscope/agent/_a2a_agent.py:189-207]()`、`[src/agentscope/state/_a2a_state.py:1-23]()`。

当来自远程 A2A 服务器的响应块到达时，`A2AAgent` 通过 `_parts_to_events()` 将传入的 parts 映射为原生 AgentScope 事件流：
- 文本 parts 流入 `TextBlockStartEvent`、`TextBlockDeltaEvent` 和 `TextBlockEndEvent`（映射到 `TextBlock`）`[src/agentscope/agent/_a2a_agent.py:53-106]()`。
- 原始二进制与 URL parts 映射到 `DataBlockStartEvent`、`DataBlockDeltaEvent` 和 `DataBlockEndEvent`（映射到 `DataBlock`）`[src/agentscope/agent/_a2a_agent.py:108-149]()`。

### 自然语言到代码实体空间：A2A 互操作
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        ClientInputQuery["ClientInputQuery"] --> A2AAgentClientAdapter["A2AAgentClientAdapter"]
        A2AAgentClientAdapter --> A2ATransport["A2ATransport"]
        A2ATransport --> RemoteAgentScopeExecutorServer["RemoteAgentScopeExecutorServer"]
        RemoteAgentScopeExecutorServer --> DashScopeChatModel["DashScopeChatModel"]
    end
    subgraph "CodeEntitySpace"
        UserMsg["UserMsg"] --> A2AAgent["A2AAgent"]
        A2AAgent --> SdkClient["Client"]
        SdkClient --> AgentScopeExecutor["AgentScopeExecutor"]
        AgentScopeExecutor --> Agent["Agent"]
    end
```
*图 4：A2A 远程互操作的自然语言到代码实体空间映射。*

来源：`[src/agentscope/agent/_a2a_agent.py:40-207]()`、`[src/agentscope/state/_a2a_state.py:1-23]()`

---
