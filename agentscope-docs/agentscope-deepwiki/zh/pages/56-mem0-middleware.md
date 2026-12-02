# Mem0 中间件

## 目的与范围

`Mem0Middleware`（`[examples/long_term_memory/mem0/README.md:34-37]()`）利用 [mem0](https://github.com/mem0ai/mem0) 基于向量的记忆引擎，为 AgentScope 智能体提供跨会话的持久记忆（`[examples/long_term_memory/mem0/README.md:3-5]()`）。它在推理之前检索相关的历史事实，并在跨独立会话的行动之后持久化新的洞察（`[examples/long_term_memory/mem0/README.md:5-8]()`）。

Sources: `[examples/long_term_memory/mem0/README.md:3-37]()`

---

## 架构与数据流

该中间件通过 `on_reply` 钩子集成到智能体执行生命周期中，同时支持开源（`mem0.AsyncMemory`）和托管（`mem0.AsyncMemoryClient`）后端（`[examples/long_term_memory/mem0/README.md:10-17]`、`[examples/long_term_memory/mem0/README.md:74-76]()`）。

### 图：记忆生命周期与执行流程
以下时序图展示了在 `both` 模式的单轮对话期间，`Agent`、`Mem0Middleware`（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:86-88]()`）与 `mem0` 后端之间的交互，并将执行步骤映射到代码实体。

```mermaid
sequenceDiagram
    participant U as "User"
    participant A as "Agent"
    participant M as "Mem0Middleware"
    participant B as "AsyncMemory"
    
    U->>A: "UserMsg"
    A->>M: "on_reply (pre-hook)"
    M->>B: "search(query=UserMsg)"
    B-->>M: "[Fact 1, Fact 2]"
    M-->>A: "Continue"
    
    A->>A: "Ingest UserMsg"
    A->>M: "Emit ReplyStartEvent"
    M->>A: "state.context.append(HintBlock)"
    
    A->>A: "Reasoning (LLM)"
    opt Agent-Controlled Search
        A->>M: "_SearchMemoryTool (search_memory)"
        M->>B: "search(kw)"
        B-->>M: "[Fact 3]"
        M-->>A: "ToolResultBlock"
    end
    
    A->>A: "Acting / Reply Generation"
    A-->>U: "AssistantMsg"
    
    A->>M: "on_reply (post-hook)"
    M->>B: "add([UserMsg, AssistantMsg])"
    B-->>M: "Done"
```
Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:86-88]`, `[examples/long_term_memory/mem0/oss_demo.py:93-152]()`

---

## 构造路径与配置

该中间件提供三种不同的构造路径（`[examples/long_term_memory/mem0/README.md:41-94]()`）：

| 路径 | 必需参数 | 行为 |
| :--- | :--- | :--- |
| **模型** | `chat_model`、`embedding_model` | 使用 AgentScope 模型构建本地 OSS `AsyncMemory`（`[examples/long_term_memory/mem0/README.md:44-51]()`）。 |
| **模型 + 配置** | `chat_model`、`embedding_model`、`mem0_config` | 用 AgentScope 适配器覆盖 `mem0_config` 中的 `.llm` 和 `.embedder`，同时保留其他设置（`[examples/long_term_memory/mem0/README.md:60-72]()`）。 |
| **客户端** | `client` | 接受预构建的 `AsyncMemory` 或 `AsyncMemoryClient`，其优先级绝对高于模型参数（`[examples/long_term_memory/mem0/README.md:74-94]()`）。 |

Sources: `[examples/long_term_memory/mem0/README.md:41-110]()`

---

## 运行模式

`mode` 参数用于配置检索行为（`[examples/long_term_memory/mem0/README.md:122-125]()`）：

1. **`static_control`**：在轮次开始前自动查询 mem0，并将检索到的事实注入 `state.context`，在轮次结束后回写对话（`[examples/long_term_memory/mem0/README.md:127-145]()`）。
2. **`agent_control`**：暴露 `search_memory` 和 `add_memory` 工具，不进行自动上下文注入或回写（`[examples/long_term_memory/mem0/README.md:147-164]()`）。
3. **`both`（默认）**：将自动检索/回写与智能体可调用的记忆工具相结合（`[examples/long_term_memory/mem0/README.md:166-168]()`）。

Sources: `[examples/long_term_memory/mem0/README.md:122-168]()`

---

## AgentScope 适配器架构

适配器层将同步的 `mem0` 接口转换为异步的 AgentScope 模型（`[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:2-16]()`）。

### 图：自然语言空间到代码实体空间（适配器模式）

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        LS1["mem0MemoryExtraction"]
        LS2["mem0EmbeddingGeneration"]
    end

    subgraph "CodeEntitySpace"
        L_BASE["LLMBase"]
        E_BASE["EmbeddingBase"]
        AS_LLM["AgentScopeLLM"]
        AS_EMB["AgentScopeEmbedding"]
        BRIDGE["_AsyncBridge"]
        CM_BASE["ChatModelBase"]
        EM_BASE["EmbeddingModelBase"]
    end

    LS1 --> L_BASE
    LS2 --> E_BASE
    L_BASE --> AS_LLM
    E_BASE --> AS_EMB
    AS_LLM --> BRIDGE
    AS_EMB --> BRIDGE
    BRIDGE -.->|"run_coroutine_threadsafe"| CM_BASE
    BRIDGE -.->|"run_coroutine_threadsafe"| EM_BASE
```
Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:63-120]`, `[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:255-274]()`

- **`_AsyncBridge`**：在守护线程上维护专用事件循环，以便从同步的 mem0 调用中执行异步 AgentScope 协程（`[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:63-88]()`）。
- **`AgentScopeLLM`**：通过 `ChatModelBase` 路由生成请求，实现 `mem0.llms.base.LLMBase`（`[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:94-120]()`）。
- **`AgentScopeEmbedding`**：通过 `EmbeddingModelBase` 实现 `mem0.embeddings.base.EmbeddingBase`（`[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:255-274]()`）。

Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:1-274]()`

---

## 记忆工具与回退逻辑

在 `agent_control` 或 `both` 模式下运行时，该中间件会注册专用工具（`[src/agentscope/middleware/_longterm_memory/_mem0/_tools.py:3-10]()`）：

- **`_SearchMemoryTool`（`search_memory`）**：通过 `asyncio.gather` 执行并行关键词搜索，并对结果去重（`[src/agentscope/middleware/_longterm_memory/_mem0/_tools.py:61-149]()`）。
- **`_AddMemoryTool`（`add_memory`）**：持久化结构化事实，并带有回退提取机制，以保障存储可靠性（`[src/agentscope/middleware/_longterm_memory/_mem0/_tools.py:151-225]`、`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:441-477]()`）。

Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_tools.py:61-225]`, `[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:441-477]()`

---

## 上下文注入与提示词

- **系统提示词**：追加 `DEFAULT_TOOL_INSTRUCTIONS`，以指导模型使用记忆工具（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:77-83]()`）。
- **上下文提示**：在收到 `ReplyStartEvent` 时，追加一条包含 `HintBlock` 的 `AssistantMsg`（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:346-383]()`）。

常量：
- `DEFAULT_MEMORY_SECTION_HEADER`：`"## Relevant memories from past conversations"`（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:71]()`）。
- `DEFAULT_MEMORY_SECTION_INTRO`：相关性指令字符串（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:72-75]()`）。

Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:71-83]`, `[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:346-383]()`

---

## 示例用法（`oss_demo.py`）

可运行脚本 `examples/long_term_memory/mem0/oss_demo.py` 演示了使用开源后端为 `user_id="alice"` 提供跨会话记忆持久化（`[examples/long_term_memory/mem0/oss_demo.py:2-27]()`）。它在执行前清理本地状态，并从 `agent.reply_stream` 流式输出响应（`[examples/long_term_memory/mem0/oss_demo.py:120-174]()`）。

Sources: `[examples/long_term_memory/mem0/oss_demo.py:2-174]()`

---
