# ReMeMiddleware

`ReMeMiddleware` 为 AgentScope 智能体提供基于文件的长期记忆系统，由 [ReMe](https://github.com/agentscope-ai/ReMe) 工具包驱动 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:4-7]()。与基于服务的记忆系统不同，ReMe 以**进程内**方式嵌入，在与智能体相同的内存空间中运行，无需单独的服务器或外部数据库进程 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:4-7]()。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:4-7]()

## 目的与范围

`ReMeMiddleware` 在进程内嵌入 ReMe 应用，通过 AgentScope 模型抽象配置聊天和嵌入后端 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:4-7]()。它管理对话记忆生命周期——包括自动回写、夜间整合和搜索——同时隔离会话写入，并提供灵活的检索模式（`static_control`、`agent_control` 和 `both`）[src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:14-31]()。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:4-32]()

## 概览与核心架构

`ReMeMiddleware` 通过 `on_reply` 钩子监听对话来记录记忆 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:14-16]()。它在每次回复后使用由 LLM 支持的 `auto_memory` 作业执行自动回写，以从对话中提取并持久化关键事实 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:14-16]()。该中间件管理一个内部 `reme.ReMe` 应用实例，并将 AgentScope 的 `ChatModelBase` 和 `EmbeddingModelBase` 桥接到 ReMe 的内部组件 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:89-92]()。

### 关键特性
- **进程内存储**：记忆存储在本地工作区目录中，使文件版本管理和检查变得简单直接 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:92-93]()。
- **自动回写**：每次交互后，通过 `auto_memory` 作业在后台自动进行记忆提取，无需显式调用智能体工具 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:14-16]()，[examples/long_term_memory/reme/README.md:10-14]()。
- **并发检索**：搜索任务使用 `asyncio.Task` 与智能体的回复过程并行运行，以最小化推理循环期间的延迟开销 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:22-23]()。
- **会话隔离与作用域**：写入按 `session_id` 限定作用域（在钩子触发时从 `agent.state.session_id` 动态读取），而搜索是工作区范围的，从而支持跨不同会话 ID 的跨会话回忆 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:28-31]()，[examples/long_term_memory/reme/README.md:131-143]()。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:14-31](), [examples/long_term_memory/reme/README.md:10-14](), [examples/long_term_memory/reme/README.md:131-143]()

## 架构与数据流

以下图将记忆生命周期的自然语言概念桥接到 `src/agentscope/middleware/_longterm_memory/_reme/_middleware.py` 中的具体代码实体（`Agent.reply_stream`、`ReMeMiddleware`、`_search` 和 `_run_job`）。

自然语言空间到代码实体空间：ReMe 中间件执行流程
```mermaid
graph TD
    subgraph NaturalLanguageSpace["Natural Language Space"]
        A["Agent Reply Processing"] --> B["Pre-Reply Hook"]
        B --> C["Reasoning & Polling"]
        C --> D["Post-Reply Write-Back"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
        A1["Agent_reply_stream[\"Agent.reply_stream()\"]"] --> B1["ReMeMiddleware_on_reply_pre[\"ReMeMiddleware.on_reply() (pre)\"]"]
        B1 --> C1["ReMeMiddleware_on_reasoning[\"ReMeMiddleware.on_reasoning()\"]"]
        C1 --> D1["ReMeMiddleware_on_reply_post[\"ReMeMiddleware.on_reply() (post)\"]"]
    end

    A --> A1
    B --> B1
    C --> C1
    D --> D1

    B1 -- "Spawns async task" --> E1["ReMeMiddleware__search[\"ReMeMiddleware._search()\"]"]
    C1 -- "Polls & injects HintBlock" --> F1["MessageContext[\"state.context\"]"]
    D1 -- "Dispatches job" --> G1["ReMeApp_run_job[\"ReMe.run_job('auto_memory')\"]"]
```
Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:20-26](), [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:103-109](), [examples/long_term_memory/reme/README.md:87-101]()

自然语言空间到代码实体空间：组件交互流程
```mermaid
graph TD
    subgraph NaturalLanguageSpace["Natural Language Space"]
        N1["Application Initialization"] --> N2["Exposing Memory Tools"]
        N2 --> N3["Executing Memory Operation"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
        C1["ReMeMiddleware__ensure_started[\"ReMeMiddleware._ensure_started()\"]"] --> C2["ReMeMiddleware_list_tools[\"ReMeMiddleware.list_tools()\"]"]
        C2 --> C3["MemorySearchTool___call__[\"_MemorySearchTool.__call__()\"]"]
    end

    N1 --> C1
    N2 --> C2
    N3 --> C3

    C1 --> D1["ReMeApp_start[\"ReMe.start()\"]"]
    C2 --> D2["_build_memory_tools[\"_build_memory_tools()\"]"]
    C3 --> D3["ReMeMiddleware__search[\"ReMeMiddleware._search()\"]"]
```
Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:111-113](), [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:51-53](), [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:88-129]()

## 配置参数

该中间件使用一个继承自 Pydantic `BaseModel` 的嵌套 `Parameters` 类来定义用户可调设置 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:131-137]()。该 Schema 由 Agent Service 解析，以渲染配置表单 [examples/long_term_memory/reme/README.md:49-50]()。

| 参数 | 类型 | 描述 |
| :--- | :--- | :--- |
| `chat_model` | `ChatModelBase \| None` | 注入到嵌入式应用默认命名 LLM 组件的 AgentScope 聊天模型，在应用生命周期内固定不变。当为 `None` 时，由 AgentScope ReMe 配置提供 LLM。`auto_memory` 回写需要此项 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:140-149]()。 |
| `embedding_model` | `EmbeddingModelBase \| None` | 注入到嵌入式应用默认命名嵌入组件的 AgentScope 嵌入模型，在应用生命周期内固定不变。在 AgentScope 最小配置中，`None` 使搜索仅基于关键词；提供模型则启用向量搜索 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:151-161]()。 |
| `mode` | `Literal["static_control", "agent_control", "both"]` | 智能体从 ReMe 检索的方式（所有模式下回写都会自动运行）[src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:163-173]()。 |
| `top_k` | `int` | 每次搜索查询检索的最大记忆数量（默认：5）[src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:175-177]()。 |

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:131-177](), [examples/long_term_memory/reme/README.md:52-65]()

## 检索模式

ReMe 支持三种检索模式：

1.  **`static_control`**：
    *   **行为**：中间件在回复开始时发起搜索，与回复并发运行一个异步任务 [examples/long_term_memory/reme/README.md:90-91]()。
    *   **注入**：在 `on_reasoning` 期间，中间件轮询后台任务。任务完成后，它会将一条 `AssistantMsg` 追加到 `state.context`，其中包含携带检索到记忆的 `HintBlock` [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:20-23]()，[examples/long_term_memory/reme/README.md:92-94]()。该消息使用 `name="memory"`，并包含标准的头部和介绍文本 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:71-76]()。
    *   **尽力而为**：如果推理在后台搜索任务完成之前结束，则该轮次会跳过提示 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:23]()，[examples/long_term_memory/reme/README.md:94-99]()。

2.  **`agent_control`**：
    *   **行为**：直接向智能体暴露 `memory_search(query, limit)` 工具 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:24-25]()，[examples/long_term_memory/reme/README.md:108-109]()。
    *   **手动**：不会发生自动检索。系统提示词指令指导智能体何时调用该工具 [examples/long_term_memory/reme/README.md:121-123]()。

3.  **`both`（默认）**：
    *   **行为**：将自动后台检索/注入与基于工具的检索相结合 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:26]()，[examples/long_term_memory/reme/README.md:125-129]()。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:17-27](), [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:163-173](), [examples/long_term_memory/reme/README.md:87-129]()

## 实现细节

### 延迟初始化
该中间件不会在实例化时启动 ReMe 应用。它在首次钩子调用期间或调用 `list_tools()` 时延迟调用 `_ensure_started()` [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:111-113]()。

### 记忆注入与 HintBlock
在 `on_reasoning` 期间，会轮询已完成的后台搜索任务，并将其结果格式化为 `HintBlock`，封装在 `name="memory"` 的 `AssistantMsg` 中 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:71-76]()，[src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:20-23]()。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:71-76](), [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:20-23]()

### 记忆搜索工具与回写逻辑
`memory_search` 工具允许智能体显式查询长期记忆 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:24-25]()。回复后钩子会调用 `auto_memory`，它利用配置的 `chat_model` 提取并持久化对话交互 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:14-16]()。提供 `embedding_model` 会为语义搜索配置向量存储 [examples/long_term_memory/reme/README.md:77-80]()。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:14-16](), [examples/long_term_memory/reme/README.md:77-80](), [src/agentscope/middleware/_longterm_memory/_reme/_config.py:77-149]()

## 示例用法

以下示例在 `both` 模式下为智能体配置 `ReMeMiddleware`：

```python
from agentscope.agent import Agent
from agentscope.middleware import ReMeMiddleware
from agentscope.tool import Toolkit
from agentscope.model import DashScopeChatModel
from agentscope.embedding import DashScopeEmbeddingModel
from agentscope.credential import DashScopeCredential

DashScopeCredential.set_api_key("YOUR_DASHSCOPE_API_KEY")
my_llm = DashScopeChatModel(model_name="qwen-max")
my_embedding = DashScopeEmbeddingModel(model_name="text-embedding-v2")

mw = ReMeMiddleware(
    workspace_dir=".reme_data",
    parameters=ReMeMiddleware.Parameters(
        chat_model=my_llm,
        embedding_model=my_embedding,
        mode="both"
    ),
)

agent = Agent(
    name="Assistant",
    model=my_llm,
    toolkit=Toolkit(tools=await mw.list_tools()),
    middlewares=[mw],
)
```
Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:115-129](), [examples/long_term_memory/reme/reme_demo.py:50-65]()

---
