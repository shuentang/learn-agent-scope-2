# 概述

本文介绍 AgentScope 2.0、其设计理念、核心能力以及高层系统架构 [README.md:64-70]()、[README_zh.md:64-70]()。本文是理解该框架各主要子系统如何集成、从而支持构建可用于生产的多智能体应用的入口。

有关安装选项、可选依赖组、Redis 环境设置以及运行示例智能体服务，请参阅[安装与设置](#1.1) [examples/agent_service/README.md:14-41]()。有关单一 `Agent` 类、消息块、工具包、工作区、中间件、权限引擎、事件流、消息总线以及 ReAct 循环等基础构建块的详细技术说明，请参阅[核心概念与架构](#1.2) [README.md:124-135]()。

来源：[README.md:64-70]()、[README_zh.md:64-70]()、[examples/agent_service/README.md:14-41]()、[README.md:124-135]()

---

## 什么是 AgentScope 2.0？

AgentScope 2.0 是一个可用于生产、易于使用的智能体框架，它提供必要的抽象，旨在跟上不断演进的 LLM 能力 [README.md:64-66]()、[README_zh.md:64-66]()。该框架要求 **Python 3.11** 或更高版本 [README.md:102-102]()、[README_zh.md:102-102]()，并在版本 `2.0.12dev` 下运行 [src/agentscope/_version.py:4-4]()。

AgentScope 2.0 不采用僵化的提示词和带有主观倾向的编排来约束模型，而是利用模型原生的推理与工具使用能力来构建灵活的多智能体工作流 [README.md:68-70]()、[README_zh.md:68-70]()。它全面支持多智能体团队、持久长期记忆、分布式检索增强生成（RAG）以及基于 FastAPI 的多租户智能体服务 [README.md:76-85]()、[README_zh.md:75-85]()。

来源：[README.md:64-102]()、[README_zh.md:64-102]()、[src/agentscope/_version.py:4-4]()

---

## 设计理念

AgentScope 2.0 的核心设计理念围绕若干架构支柱展开：

1.  **智能体化 LLM**：优先采用模型驱动的推理和动态工具调用，而非硬编码的控制流 [README.md:68-70]()、[README_zh.md:68-70]()。
2.  **单一核心智能体抽象**：将推理、工具管理和事件流统一到一致的 `Agent` 类中 [README.md:124-135]()。
3.  **延迟导入**：第三方库依赖严格在使用点导入，以保持轻量级核心运行时 [.github/copilot-instructions.md:10-18]()。
4.  **可观测执行**：异步事件流和追踪集成可深入观察智能体执行情况 [README.md:132-132]()。
5.  **生产部署**：通过 Redis 和异步 SQLAlchemy 存储后端，原生支持多租户状态持久化 [examples/agent_service/README.md:3-7]()。

有关详细的架构原则和核心类，请参阅[核心概念与架构](#1.2)。

来源：[README.md:68-70]()、[README_zh.md:68-70]()、[README.md:124-135]()、[.github/copilot-instructions.md:10-18]()、[examples/agent_service/README.md:3-7]()

---

## 高层架构

AgentScope 2.0 将其架构划分为不同的模块化层次，将应用入口与核心执行逻辑、模型工具以及基础设施后端清晰分离。

### 标题：系统架构图
```mermaid
graph TB
    subgraph "AppAndServiceLayer"
        WebUI["WebUI"]
        AgentService["AgentService"]
        FastAPI["FastAPIRouters"]
    end
    
    subgraph "AgentLayer"
        Agent["Agent"]
        ReActLoop["ReActLoop"]
        EventStream["AgentEventStream"]
        Middleware["MiddlewareBase"]
    end
    
    subgraph "ModelAndToolingLayer"
        ModelBase["ChatModelBase"]
        Toolkit["Toolkit"]
        MCP["MCPClient"]
        RAG["KnowledgeBase"]
        Memory["LongTermMemory"]
    end
    
    subgraph "InfrastructureLayer"
        Workspace["WorkspaceBase"]
        Storage["RedisStorage"]
        OTel["OpenTelemetryTracing"]
    end
    
    WebUI --> AgentService
    AgentService --> FastAPI
    FastAPI --> Agent
    
    Agent --> ReActLoop
    Agent --> ModelBase
    Agent --> Toolkit
    Agent --> Workspace
    Agent --> Middleware
    
    Middleware --> Memory
    ReActLoop --> EventStream
    Toolkit --> MCP
    AgentService --> Storage
    Agent --> OTel
```

来源：[README.md:76-85]()、[README_zh.md:75-85]()、[README.md:124-135]()

---

## 主要子系统

该框架组织为多个专门子系统，旨在无缝互操作。每个子系统都在专门的 wiki 页面中详细介绍。

| 子系统 | 关键代码实体 | 用途 | Wiki 章节 |
|---|---|---|---|
| **智能体系统** | `Agent`、`AgentEvent`、`MiddlewareBase` | 核心智能体架构、执行循环和中间件钩子 | [智能体系统](#2) |
| **模型集成** | `ChatModelBase`、`FormatterBase`、`CredentialBase` | 跨提供商的统一 LLM 抽象，并具备稳健的格式化能力 | [模型集成](#3) |
| **工具系统** | `Toolkit`、`ToolBase`、`MCPClient` | 工具编排、函数包装器以及模型上下文协议支持 | [工具系统](#4) |
| **工作区** | `WorkspaceBase`、`LocalWorkspace` | 沙箱化的本地和远程执行环境（Docker、K8s、E2B） | [工作区系统](#5) |
| **智能体服务** | `FastAPI`、`RedisStorage`、`MessageBus` | 多租户、多会话的生产服务层 | [智能体服务（应用层）](#6) |
| **RAG 系统** | `KnowledgeBase`、`VectorStoreBase`、`RAGMiddleware` | 具有多后端向量存储的检索增强生成流水线 | [RAG 系统](#10) |
| **记忆系统** | `Mem0Middleware`、`ReMeMiddleware`、`AgenticMemoryMiddleware` | 长期记忆集成后端 | [长期记忆](#9.5) |

来源：[README.md:124-136]()、[src/agentscope/middleware/__init__.py:5-10]()

---

## 消息协议与事件

AgentScope 2.0 通过其消息与事件协议，在自然语言智能体交互与强类型代码实体之间建立严格的对应关系。

### 标题：自然语言到代码的映射桥梁
```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        UserMsgNL["User Message"]
        AssistantReplyNL["Assistant Reply"]
        ThoughtNL["Internal Reasoning"]
        ToolCallNL["Action Tool Call"]
        MemoryNL["Long-Term Memory Hint"]
    end

    subgraph "CodeEntitySpace"
        MsgClass["Msg[src/agentscope/message/_msg.py]"]
        TextBlk["TextBlock[src/agentscope/message/_block.py]"]
        ThinkBlk["ThinkingBlock[src/agentscope/message/_block.py]"]
        ToolBlk["ToolCallBlock[src/agentscope/message/_block.py]"]
        HintBlk["HintBlock[src/agentscope/message/_block.py]"]
        EvtType["EventType[src/agentscope/event/_event.py]"]
    end

    UserMsgNL --> MsgClass
    AssistantReplyNL --> TextBlk
    ThoughtNL --> ThinkBlk
    ToolCallNL --> ToolBlk
    MemoryNL --> HintBlk
    MsgClass -.-> EvtType
```

来源：[README.md:124-135]()

---

## 社区与资源

*   **文档**：[https://docs.agentscope.io/](https://docs.agentscope.io/)
*   **GitHub 仓库**：[https://github.com/agentscope-ai/agentscope](https://github.com/agentscope-ai/agentscope)
*   **Discord 社区**：[https://discord.gg/eYMpfnkG8h](https://discord.gg/eYMpfnkG8h)
*   **许可证**：Apache 2.0 [README.md:46-51]()

来源：[README.md:11-51]()、[README.md:94-96]()

---
