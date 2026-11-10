# 长期记忆

AgentScope 2.0 中的长期记忆为用户偏好、过往交互以及跨多个会话的持久事实提供持久化存储 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:1-32]()。与受模型 token 窗口限制的短期上下文不同，长期记忆使智能体能够回忆相关的历史信息，从而随时间推移保持个性化且一致的行为 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:1-32]()。

AgentScope 为长期记忆提供了三种不同的中间件实现，每种都面向不同的架构需求和存储后端。作为总体概览，本页介绍核心后端。有关细粒度的实现细节、构造参数和示例，请参阅子页面：
- [Mem0 中间件](#9.5.1) —— `Mem0Middleware`：构造路径、模式、搜索/添加记忆工具、提示词、回退逻辑、AgentScope 适配器、OSS 与托管版，以及示例。
- [ReMeMiddleware](#9.5.2) —— `ReMeMiddleware`：基于文件的记忆：参数、检索模式、延迟初始化、回写、并发、`HintBlock` 注入、会话隔离、`memory_search` 工具、示例。
- [AgenticMemoryMiddleware](#9.5.3) —— `AgenticMemoryMiddleware`：基于 Markdown 文件的记忆：记忆类型、`MEMORY.md` 索引、主题 frontmatter、由智能体驱动的读/写、工作区范围的持久化。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:1-32](), [src/agentscope/middleware/__init__.py:7-10]()

## 记忆后端比较

| 后端 | 实现类 | 存储类型 | 控制机制 | 关键特性 |
|:---|:---|:---|:---|:---|
| **Mem0** | `Mem0Middleware` | 向量数据库（Qdrant/托管版） | 混合（自动 + 工具） | 生产级、跨会话向量记忆，带提取流水线 [examples/long_term_memory/mem0/README.md:1-12]() |
| **ReMe** | `ReMeMiddleware` | 本地文件（Markdown/JSON） | 混合（自动 + 工具） | 进程内、基于文件的记忆，支持自动增量回写 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:4-18]() |
| **Agentic** | `AgenticMemoryMiddleware` | Markdown 文件 | 智能体驱动（工具） | 自管理记忆，智能体显式读写 Markdown 索引 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:1-20]() |

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:88-129](), [examples/long_term_memory/mem0/README.md:123-171](), [src/agentscope/middleware/__init__.py:7-10]()

## 架构概览

长期记忆通过定义在 `src/agentscope/middleware/_base.py` 中的 `MiddlewareBase` 抽象集成 [src/agentscope/middleware/_base.py:13-25]()。这些中间件包装智能体执行循环，拦截 `on_reply()`、`on_reasoning()` 和回复后处理等钩子，以执行检索和持久化操作。

### 图：记忆中间件逻辑流程
```mermaid
graph TD
    subgraph AgentLoop ["AgentLoopCodeSpace"]
        REPLY["Agent.reply_stream()"]
        REASON["MiddlewareBase.on_reasoning()"]
        POST["MiddlewareBase.on_reply()"]
    end

    subgraph MiddlewareBackends ["MiddlewareCodeSpace"]
        MEM0["Mem0Middleware"]
        REME["ReMeMiddleware"]
        AGENTIC["AgenticMemoryMiddleware"]
    end

    subgraph StorageSpace ["StorageSpaceEntities"]
        VDB["Vector Store / Qdrant"]
        FILES["Local Workspace Files"]
        MD["MEMORY.md / Topic Files"]
    end

    REPLY -->|"invokes retrieval"| MEM0
    REPLY -->|"invokes retrieval"| REME
    MEM0 -->|"AsyncMemory client"| VDB
    REME -->|"run_job('search')"| FILES
    REASON -->|"injects HintBlock"| REPLY
    POST -->|"auto_memory / add"| VDB
    POST -->|"auto_memory / add"| FILES
    POST -->|"auto_memory / add"| MD
```
Sources: [src/agentscope/middleware/_base.py:13-32](), [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:88-113](), [examples/long_term_memory/mem0/README.md:1-40]()

## 可用后端

### Mem0 中间件
`Mem0Middleware` 集成了 `mem0` 库，既支持通过 Qdrant 的本地 OSS 部署，也支持托管的 Mem0 Platform [examples/long_term_memory/mem0/README.md:1-12]()。它使用内部适配器将 AgentScope 聊天模型和嵌入模型桥接到 `AsyncMemory` 客户端 [examples/long_term_memory/mem0/README.md:43-94]()。该中间件提供三种构造路径，允许灵活配置模型和 `mem0_config` [examples/long_term_memory/mem0/README.md:41-94]()。它支持 `static_control`、`agent_control` 和 `both` 模式进行记忆检索与回写 [examples/long_term_memory/mem0/README.md:123-168]()。

有关详细的构造路径、模式（`static_control`、`agent_control`、`both`）和工具暴露，请参阅 [Mem0 中间件](#9.5.1)。

Sources: [examples/long_term_memory/mem0/README.md:1-42](), [src/agentscope/middleware/_longterm_memory/__init__.py:5]()

### ReMeMiddleware
`ReMeMiddleware` 在进程内嵌入 `reme-ai` 应用，利用本地文件结构实现零服务部署 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:4-18]()。它监听 `on_reply` 钩子以执行自动增量回写（`auto_memory`），同时通过 `agent.state.session_id` 动态限定会话范围 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:14-31]()。嵌入的 ReMe 应用使用聚焦于对话记忆生命周期的最小配置，包括回写、梦境整合和搜索 [src/agentscope/middleware/_longterm_memory/_reme/_config.py:4-14]()。检索模式包括 `static_control`、`agent_control` 和 `both` [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:163-167]()。

有关参数、检索模式、后台任务协调和会话隔离，请参阅 [ReMeMiddleware](#9.5.2)。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:88-129](), [examples/long_term_memory/reme/README.md:1-33](), [src/agentscope/middleware/_longterm_memory/_reme/_config.py:4-14]()

### AgenticMemoryMiddleware
`AgenticMemoryMiddleware` 提供了一种透明的、基于 Markdown 的记忆架构，其中智能体是主要维护者 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:1-20]()。它依赖 `MEMORY.md` 索引文件以及工作区范围目录中的主题专属 frontmatter 文档。智能体使用显式工具读取、写入和管理其记忆，使记忆系统完全可被智能体自身观察和控制。

有关操作机制、智能体驱动的读/写工具流程以及工作区持久化，请参阅 [AgenticMemoryMiddleware](#9.5.3)。

Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:1-20](), [src/agentscope/middleware/_longterm_memory/__init__.py:4]()

## 系统实体映射

此图将架构抽象映射到代码库中的具体代码类和方法，在自然语言概念与代码实体空间之间架起桥梁。

### 图：代码实体关联
```mermaid
classDiagram
    class Agent {
        +AgentState state
        +Toolkit toolkit
        +list middlewares
        +reply_stream(Msg)
    }
    class MiddlewareBase {
        <<interface>>
        +on_reply()
        +on_reasoning()
        +on_acting()
    }
    class Mem0Middleware {
        -AsyncMemory client
        +list_tools()
        +on_reply(agent, x, y)
    }
    class ReMeMiddleware {
        -ReMe _app
        +list_tools()
        +on_reply(agent, x, y)
        +on_reasoning(agent, x, y)
    }
    class AgenticMemoryMiddleware {
        -LocalBackend backend
        +on_reasoning(agent, x, y)
    }

    Agent "1" *-- "many" MiddlewareBase : "calls hooks"
    MiddlewareBase <|-- Mem0Middleware
    MiddlewareBase <|-- ReMeMiddleware
    MiddlewareBase <|-- AgenticMemoryMiddleware
    ReMeMiddleware ..> Agent : "injects HintBlock"
    Mem0Middleware ..> Agent : "injects AssistantMsg"
```
Sources: [src/agentscope/middleware/_base.py:13-30](), [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:88-129](), [src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:1-40]()

## 安装

长期记忆后端需要可选依赖，这些依赖通过项目 extras 管理：

```bash
# For Mem0 backend
pip install "agentscope[memory-mem0]"

# For ReMe backend
pip install "agentscope[memory-reme]"
```

Sources: [examples/long_term_memory/mem0/README.md:19-30](), [examples/long_term_memory/reme/README.md:28-30]()

---
