# 术语表

## 目的与范围

本 wiki 页面定义 AgentScope 2.0 中使用的代码库特定术语、行话、缩写和领域概念。它为 ReAct 循环、消息协议、工具包、工作区环境和实时语音子系统等核心组件提供技术定义、架构背景和代码位置指引。

---

## 1. 核心抽象与工具系统

### Msg 与内容块
`Msg` 是 AgentScope 中智能体之间数据交换的基本单元，封装了发送者身份、角色以及一组结构化内容块序列 [src/agentscope/message/_base.py:70-118]()。内容块表示消息中的类型化载荷，包括 `TextBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`、`DataBlock`（用于通过 `Base64Source` 或 `URLSource` 承载多模态媒体）以及 `HintBlock` [src/agentscope/message/_base.py:9-22]()。

**自然语言到代码实体的映射：消息与块协议**

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL1["User question / text"]
        NL2["Model reasoning process"]
        NL3["Tool execution invocation"]
        NL4["Multimodal image/audio data"]
    end

    subgraph "CodeEntitySpace"
        TB["TextBlock(type='text')"]
        ThB["ThinkingBlock(type='thinking')"]
        TCB["ToolCallBlock(type='tool_call')"]
        DB["DataBlock(type='data')"]
    end

    NL1 --> TB
    NL2 --> ThB
    NL3 --> TCB
    NL4 --> DB

    TB --> Msg["Msg(role='user'|'assistant', content=[...])"]
    ThB --> Msg
    TCB --> Msg
    DB --> Msg
```
Sources: [src/agentscope/message/_base.py:70-118](), [src/agentscope/message/_base.py:9-22]()

### AgentEvent
智能体执行期间发出的异步流式事件（例如 `ReplyStartEvent`、`TextBlockDeltaEvent`、`ToolCallStartEvent`、`RequireUserConfirmEvent` 等），使 UI 和消费者能够跟踪细粒度的生命周期步骤 [src/agentscope/agent/_agent.py:36-66]()。

Sources: [src/agentscope/agent/_agent.py:36-66]()

### 工具包与 ToolGroup
`Toolkit` 是中央编排器，负责注册、校验并执行工具函数、MCP 客户端和 skill [src/agentscope/tool/_toolkit.py:88-115]()。`ToolGroup` 允许将工具组织为逻辑集合，并可在工具上下文中动态激活或停用 [src/agentscope/state/_state.py:32-45]()。

Sources: [src/agentscope/tool/_toolkit.py:88-115](), [src/agentscope/state/_state.py:32-45]()

### MCP（Model Context Protocol）
一种开放协议，使智能体能够通过支持 stdio 或 HTTP 传输层的 `MCPClient` 实例安全地连接外部工具、资源和数据源 [src/agentscope/mcp/_mcp_client.py:1-10]()。

Sources: [src/agentscope/mcp/_mcp_client.py:1-10]()

### Skill
封装好的领域知识包或提示词（例如 `agentscope-skill` 或自定义 markdown 指令），智能体可以动态发现并加载到其工作区或执行上下文中 [README.md:81]()。Skill 通过 `SkillLoaderBase` 加载 [src/agentscope/skill/_local_loader.py:10-11]()，并可使用 `SkillViewer` 工具查看 [src/agentscope/tool/_toolkit.py:166-169]()。

Sources: [README.md:81](), [src/agentscope/skill/_local_loader.py:10-11](), [src/agentscope/tool/_toolkit.py:166-169]()

### 分类器
`agentscope.classifier` 包及 `JevClassifierModel` 等模型，为智能体决策工作流提供结构化的意图与问题分类（例如 `BinaryQuestion`、`ChoiceQuestion`、`ScoreQuestion`）[README.md:81]()。

Sources: [README.md:81]()

---

## 2. 智能体执行与编排

### ReAct（Reason-Act）循环
`Agent` 类的核心执行范式：模型在生成推理/思考块或工具调用（`Acting`）、执行工具、处理结果之间交替，直到形成最终回复 [src/agentscope/agent/_agent.py:117-170]()。`ReActConfig` 控制最大迭代次数和执行超时等参数 [src/agentscope/agent/_config.py:409-442]()。

Sources: [src/agentscope/agent/_agent.py:117-170](), [src/agentscope/agent/_config.py:409-442]()

### PermissionMode 与 PermissionEngine
`PermissionEngine` 根据当前权限上下文和规则集评估工具执行请求，支持只读限制或要求用户确认（`PermissionBehavior.ASK`）等模式 [src/agentscope/agent/_agent.py:192-194]()。`PermissionMode` 是定义这些治理行为的枚举 [src/agentscope/permission/_base.py:10-20]()。

Sources: [src/agentscope/agent/_agent.py:192-194](), [src/agentscope/permission/_base.py:10-20]()

### GoalPipeline 与 SOP
更高层的编排结构。`GoalPipeline` 沿固定工作流执行多智能体序列，而标准作业流程（SOP）子系统则定义结构化的多智能体协作模式 [README.md:77](), [README_zh.md:75]()。

Sources: [README.md:77](), [README_zh.md:75]()

### A2A（Agent-to-Agent）
一种协议与互操作层（`A2AAgent`），使本地智能体能够与远程的 A2A 兼容智能体实例对话并委派任务 [README.md:85]()。

**自然语言到代码实体的映射：智能体执行与治理**

```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        Intent["Execute task with tool"]
        PermCheck["Ask user permission"]
        Workflow["Run multi-agent pipeline"]
    end

    subgraph "CodeEntitySpace"
        ReAct["Agent.reply_stream() (src/agentscope/agent/_agent.py)"]
        PE["PermissionEngine (src/agentscope/agent/_agent.py)"]
        GP["GoalPipeline / SOP Subsystem"]
    end

    Intent --> ReAct
    PermCheck --> PE
    Workflow --> GP
```
Sources: [src/agentscope/agent/_agent.py:117-194](), [src/agentscope/agent/_config.py:409-442](), [src/agentscope/permission/_base.py:10-20](), [README.md:77](), [README.md:85](), [README_zh.md:75]()

---

## 3. 工作区、环境与基础设施

### 工作区与 IsolationPolicy
`WorkspaceBase` 及其具体实现（例如 `LocalWorkspace`，或 Docker、E2B、K8s、Daytona、OpenSandbox、Bubblewrap 和 AppleContainer 等容器化后端）提供沙箱化文件系统与工具执行环境 [src/agentscope/workspace/_base.py:10-20]()。`IsolationPolicy` 定义工作区如何按租户、会话或智能体划分作用域 [src/agentscope/workspace/_manager.py:10-20]()。

Sources: [src/agentscope/workspace/_base.py:10-20](), [src/agentscope/workspace/_manager.py:10-20]()

### MessageBus
一种应用层消息基础设施，提供分布式会话锁定、事件发布/订阅以及收件箱消息投递。实现包括 Redis 存储后端 [src/agentscope/server/storage/_redis_storage.py:10-20]()。

Sources: [src/agentscope/server/storage/_redis_storage.py:10-20]()

### Hub 与 Channel
- **Hub**：资源仓库，例如 `GitHubMCPHub` 和 `ClawHub`，允许用户浏览并将 MCP 工具和 skill 安装到应用中 [docs/NEWS_zh.md:20-21]()。
- **Channel**：集成网关，将智能体服务会话连接到外部即时通讯平台（钉钉、飞书、Discord）[docs/NEWS_zh.md:16-18]()。

Sources: [docs/NEWS_zh.md:16-18](), [docs/NEWS_zh.md:20-21]()

### ChatUsage
一种数据结构，用于跟踪各次聊天模型调用中的 token 消耗指标（提示 token、补全 token、缓存读取 token、缓存创建 token）[src/agentscope/model/_base.py:10-20]()。

Sources: [src/agentscope/model/_base.py:10-20]()

---

## 4. 实时、语音与可观测性

### VAD（语音活动检测）
语音到语音流水线中的一种机制，用于检测用户语音开始/结束边界，从而控制对话轮次切换。这是 `RealtimeAgent` 中的关键组件 [README.md:84]()。

Sources: [README.md:84]()

### 实时 ModelEvent
实时多模态语音模型特有的流式事件类型（例如音频增量事件、转录更新和中断信号），由 `RealtimeAgent` 处理 [README.md:83]()。这些事件是实时智能体统一事件模型的一部分。

Sources: [README.md:83]()

---

## 5. 缩写表

| 缩写 | 全称 | 描述 | 代码位置 |
| :--- | :--- | :--- | :--- |
| **MCP** | Model Context Protocol | 用于将 LLM 连接到外部工具和数据源的标准协议。 | [src/agentscope/mcp/_mcp_client.py:1-10]() |
| **OTEL** | OpenTelemetry | 用于分布式追踪和指标收集的可观测性框架。 | [src/agentscope/opentelemetry/_trace.py:1-10]() |
| **TTS** | Text-to-Speech | 将文本输出转换为音频块或音频流的子系统。 | [src/agentscope/models/tts/_base.py:1-10]() |
| **RAG** | Retrieval-Augmented Generation | 使用检索到的知识库文档为智能体响应提供依据的框架。 | [src/agentscope/rag/_base.py:1-10]() |
| **SSE** | Server-Sent Events | 用于将智能体事件推送到 Web UI 的 HTTP 流式协议。 | [src/agentscope/server/protocol.py:1-10]() |
| **HITL** | Human-in-the-Loop | 暂停执行以等待用户确认或干预的治理机制。 | [src/agentscope/agent/_agent.py:55-58]() |
| **VAD** | Voice Activity Detection | 用于在实时语音会话中检测语音片段的音频处理技术。 | [README.md:84]() |
| **SOP** | Standard Operating Procedure | 用于多智能体协调的结构化工作流定义。 | [README.md:77]() |
| **A2A** | Agent-to-Agent | 允许智能体与远程对等智能体通信的协议。 | [README.md:85]() |

Sources: [src/agentscope/mcp/_mcp_client.py:1-10](), [src/agentscope/opentelemetry/_trace.py:1-10](), [src/agentscope/models/tts/_base.py:1-10](), [src/agentscope/rag/_base.py:1-10](), [src/agentscope/server/protocol.py:1-10](), [src/agentscope/agent/_agent.py:55-58](), [README.md:77](), [README.md:84](), [README.md:85]()
