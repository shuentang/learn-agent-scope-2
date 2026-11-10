# RAGMiddleware

## 概述与目的

`RAGMiddleware` 是 AgentScope 中间件系统的核心组件，弥合了智能体推理循环与外部知识库（`KnowledgeBase`）之间的差距。它使智能体能够通过两种不同的运行模式利用大规模向量存储进行检索增强生成（RAG）：**静态模式**（自动注入）和**智能体模式**（工具驱动）[src/agentscope/middleware/_rag.py:10-21]()。

该中间件管理智能体与一个或多个 `KnowledgeBase` 运行时句柄之间的交互，每个句柄都带有自己的嵌入模型、向量存储和元数据过滤器 [src/agentscope/middleware/_rag.py:4-8]()。在 Agent Service 架构中，当存在知识配置时，它会在智能体组装期间被附加。

来源：[src/agentscope/middleware/_rag.py:4-31]()

---

## 架构与数据流

下图说明了 `RAGMiddleware` 如何集成到智能体 ReAct 循环中，并将自然语言检索任务映射到特定代码实体。

### RAGMiddleware 执行流与代码实体映射
```mermaid
graph TD
    AgentReply["Agent.reply()"] --> MiddlewareOnReasoning["RAGMiddleware.on_reasoning()"]
    MiddlewareOnReasoning --> CheckStaticMode{"SearchConfig.mode == static"}
    CheckStaticMode -- "cur_iter == 0" --> SearchAcross["_search_across()"]
    SearchAcross --> KnowledgeBaseSearch["KnowledgeBase.search()"]
    KnowledgeBaseSearch --> InjectHint["AgentState.append_context() / HintBlock"]
    InjectHint --> EmitHintEvent["HintBlockEvent"]
    CheckStaticMode -- "agentic mode" --> RegisterTool["RAGMiddleware.list_tools() -> _SearchKnowledgeTool"]
```
来源：[src/agentscope/middleware/_rag.py:10-21]()、[src/agentscope/event.py:56]()、[src/agentscope/message.py:58]()

---

## 配置：SearchConfig

`RAGMiddleware` 的行为由 Pydantic 模型上声明的配置参数控制。这些参数控制检索策略、top-k 限制、分数阈值、提示格式化模板和重排序选项 [src/agentscope/middleware/_rag.py:23-25]()。

| 参数 | 类型 | 描述 |
| :--- | :--- | :--- |
| `mode` | `Literal["static", "agentic"]` | `"static"`（推理前自动注入）或 `"agentic"`（作为工具暴露）[src/agentscope/middleware/_rag.py:10-15]()。 |
| `top_k` | `int` | 合并和重排序后返回的最大分块数 [src/agentscope/middleware/_rag.py:151-164]()。 |
| `score_threshold` | `float \| None` | 分块被纳入所需的最低相似度分数 [src/agentscope/middleware/_rag.py:165-167]()。 |
| `hint_template` | `str` | 用于将检索内容格式化为智能体提示的模板（`_DEFAULT_HINT_TEMPLATE`）[src/agentscope/middleware/_rag.py:72-76]()。 |
| `kb_ids` | `list[str] \| None` | 要搜索的知识库 ID 列表。如果为 `None`，则搜索所有已配备的知识库 [src/agentscope/middleware/_rag.py:120-128]()。 |
| `rerank_model_name` | `str \| None` | 用于重排序的聊天模型名称 [src/agentscope/middleware/_rag.py:168-170]()。 |
| `rerank_candidate_k` | `int \| None` | 供重排序器判断而检索的顶部候选数量（上限为 `_MAX_CANDIDATE_K`）[src/agentscope/middleware/_rag.py:80-82]()。 |
| `rerank_prompt` | `str` | 重排序器提示中的指令部分（`_DEFAULT_RERANK_PROMPT`）[src/agentscope/middleware/_rag.py:84-93]()。 |

来源：[src/agentscope/middleware/_rag.py:72-93]()、[src/agentscope/middleware/_rag.py:120-128]()、[src/agentscope/middleware/_rag.py:151-170]()

---

## 运行模式

### 1. 静态模式（自动注入）
在静态模式下，中间件拦截推理钩子。在每个回复轮次的第一个推理步骤（`agent.state.cur_iter == 0`）中，中间件会：
1. 通过内部搜索例程，以新的用户轮次作为查询，在配置的知识库中执行搜索 [src/agentscope/middleware/_rag.py:15-21]()。
2. 使用 `_DEFAULT_HINT_TEMPLATE` 将结果格式化为 `HintBlock` [src/agentscope/middleware/_rag.py:72-76]()。
3. 将 `HintBlock` 注入 `agent.state.context` [src/agentscope/middleware/_rag.py:17-18]()。
4. 发出 `HintBlockEvent` [src/agentscope/event.py:11]()，以便前端界面可以显示匹配的片段 [src/agentscope/middleware/_rag.py:19-21]()。

### 2. 智能体模式（工具驱动）
在智能体模式下，中间件通过工具注册钩子提供 `_SearchKnowledgeTool` [src/agentscope/middleware/_rag.py:12-14]()。
- 智能体根据 `_SearchParams` 中定义的参数决定何时查询以及查询哪些知识库 [src/agentscope/middleware/_rag.py:105-130]()。
- 不会自动注入任何内容；搜索结果作为工具执行输出（`ToolResultBlock`）返回 [src/agentscope/message.py:61]()。

来源：[src/agentscope/middleware/_rag.py:10-21]()、[src/agentscope/middleware/_rag.py:105-130]()、[src/agentscope/event.py:11]()、[src/agentscope/message.py:61]()

---

## 代码实体映射

下图将高层 RAG 中间件概念映射到具体代码类和接口。

### RAGMiddleware 类层次结构与组件
```mermaid
classDiagram
    class MiddlewareBase {
        +"on_reasoning()"
        +"on_reply()"
    }
    class RAGMiddleware {
        +mode: Literal
        +search_config: SearchConfig
        +knowledge_bases: list
        +"on_reasoning()"
        +"list_tools()"
    }
    class _SearchKnowledgeTool {
        +name: str = "search_knowledge"
        +"call()"
    }
    class KnowledgeBase {
        +name: str
        +"search()"
    }
    class HintBlockEvent {
        +type: EventType.HINT_BLOCK
    }
    MiddlewareBase <|-- RAGMiddleware
    RAGMiddleware --> _SearchKnowledgeTool : "registers"
    RAGMiddleware --> KnowledgeBase : "queries"
    RAGMiddleware ..> HintBlockEvent : "emits"
```
来源：[src/agentscope/middleware/_rag.py:35-70]()、[src/agentscope/event.py:11]()、[src/agentscope/message.py:58]()

---

## 实现细节

### 多知识库搜索逻辑
`RAGMiddleware` 通过 `_search_across` 等辅助函数，协调跨多个 `KnowledgeBase` 实例的搜索 [src/agentscope/middleware/_rag.py:20]()。这种架构允许跨可能使用不同嵌入模型或存储后端配置的异构向量存储进行查询。

### 使用 LLM 进行重排序
当配置了 `rerank_model_name` 时，中间件会检索更大的候选集（`rerank_candidate_k`，上限为 `_MAX_CANDIDATE_K`）[src/agentscope/middleware/_rag.py:80-82]()，并使用结构化输出将结果排序委托给 LLM，排序依据为 `_DEFAULT_RERANK_PROMPT` [src/agentscope/middleware/_rag.py:84-93]()。`tests/middleware_rag_test.py` 中的单元测试使用诸如 `_RecordingRerankModel` 的桩模型验证此行为 [tests/middleware_rag_test.py:151-184]()。

来源：[src/agentscope/middleware/_rag.py:20-31]()、[src/agentscope/middleware/_rag.py:80-93]()、[tests/middleware_rag_test.py:151-184]()

---
