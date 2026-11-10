# 工具注册与适配器

## 目的与范围
本页介绍 AgentScope 2.0 中的工具注册与适配器机制。内容详细说明了 `ToolBase` 抽象基类 [src/agentscope/tool/_adapters.py:16]()，标准 Python 函数和模型上下文协议（MCP）工具如何通过 `FunctionTool` [src/agentscope/tool/_adapters.py:39-116]() 与 MCP 集成 [src/agentscope/mcp/_mcp_client.py:32]() 适配到统一的工具接口，状态注入（`is_state_injected`）[src/agentscope/tool/_adapters.py:65]()，预置参数，`MCPClient` 中的运行时请求头 [src/agentscope/mcp/_mcp_client.py:141]()，以及流式 `ToolChunk` 与 `ToolResponse` 执行模型 [src/agentscope/tool/_adapters.py:21]()。

Sources: [src/agentscope/tool/_adapters.py:16](), [src/agentscope/tool/_adapters.py:39-116](), [src/agentscope/mcp/_mcp_client.py:32](), [src/agentscope/mcp/_mcp_client.py:141](), [src/agentscope/tool/_adapters.py:21]()

---

## ToolBase 抽象类

`ToolBase` 类定义了智能体检查、授权和调用工具所需的基础协议与元数据属性。具体的工具包装器继承自 `ToolBase`，以提供统一的元数据和执行契约 [src/agentscope/tool/_adapters.py:39]()。

| 属性 / 方法 | 类型 | 说明 |
| :--- | :--- | :--- |
| `name` | `str` | 呈现给 LLM 的标识符 [src/agentscope/tool/_adapters.py:99]()。 |
| `description` | `str` | 面向智能体的说明，指导何时以及如何使用该工具 [src/agentscope/tool/_adapters.py:100]()。 |
| `input_schema` | `dict` | 定义工具参数的 JSON schema（兼容 OpenAPI）[src/agentscope/tool/_adapters.py:110]()。 |
| `is_concurrency_safe` | `bool` | 指示该工具是否可以并发执行 [src/agentscope/tool/_adapters.py:111]()。 |
| `is_read_only` | `bool` | 指示该工具是否只读取数据而无副作用 [src/agentscope/tool/_adapters.py:112]()。 |
| `is_external_tool` | `bool` | 若为 `True`，则不会直接调用工具的 `call` 方法；而是产出一个外部工具调用事件 [src/agentscope/tool/_adapters.py:48-50]()。 |
| `is_state_injected` | `bool` | 若为 `True`，则将 `AgentState` 对象作为 `_agent_state` 注入 [src/agentscope/tool/_adapters.py:65]()。 |
| `is_mcp` | `bool` | 若为 `True`，表示这是一个 MCP 工具 [src/agentscope/tool/_adapters.py:51-52]()。 |
| `mcp_name` | `str | None` | 当 `is_mcp` 为 `True` 时，表示该工具所属 MCP 服务器的名称 [src/agentscope/tool/_adapters.py:53-55]()。 |
| `call()` | `Callable` | 异步执行重写点，返回 `ToolChunk` 或异步生成器 [src/agentscope/tool/_adapters.py:140-176]()。 |
| `check_permissions()` | `Callable` | 异步方法，用于判定该工具调用是否被允许 [src/agentscope/tool/_adapters.py:119-138]()。 |

Sources: [src/agentscope/tool/_adapters.py:39-138](), [src/agentscope/tool/_adapters.py:140-176]()

---

## FunctionTool 适配器

`FunctionTool` 类包装标准 Python 函数，自动从类型注解和文档字符串中提取元数据 [src/agentscope/tool/_adapters.py:39-46]()。

### Schema 提取与规范化
`FunctionTool` 利用 `_extract_input_schema` 从函数签名（`inspect`）和文档字符串（`docstring_parser`）生成 JSON schema [src/agentscope/tool/_utils.py:190-217]()。`_remove_title_field` 辅助函数会递归地移除属性、`$defs` 和嵌套结构中多余的 `"title"` 键，以减少 LLM 的 token 消耗 [src/agentscope/tool/_utils.py:123-156]()。

Diagram: Mapping Function Metadata to LLM Schema via FunctionTool
```mermaid
graph LR
    subgraph NaturalLanguageSpace
        P1["ParameterDocstring"]
        P2["FunctionDocstringDescription"]
    end

    subgraph CodeEntitySpace
        FT[FunctionTool]
        Doc["_get_callable_docstring"]
        Sig["inspect.signature"]
        Parser["docstring_parser.parse"]
        ExtractInputSchema["_extract_input_schema"]
        RemoveTitleField["_remove_title_field"]
    end

    FT -->|"wraps"| Doc
    FT -->|"inspects"| Sig
    ExtractInputSchema -->|"uses"| Parser
    ExtractInputSchema -->|"uses"| Sig
    ExtractInputSchema -->|"generates"| JSONSchema["JSON Schema"]
    JSONSchema -->|"processed_by"| RemoveTitleField
    RemoveTitleField -->|"produces"| CleanedSchema["Cleaned JSON Schema"]
    FT -->|"uses_as_input_schema"| CleanedSchema
```
Sources: [src/agentscope/tool/_adapters.py:39-116](), [src/agentscope/tool/_utils.py:123-217]()

### 执行与异步生成器规范化
调用时，`FunctionTool` 会检查底层可调用对象返回的是可等待对象还是生成器，并将标准返回值、生成器和异步生成器执行并规范化为 `ToolChunk` 流 [src/agentscope/tool/_adapters.py:140-176]()。

Sources: [src/agentscope/tool/_adapters.py:140-176]()

---

## MCPTool 适配器与 MCPClient

`MCPTool` 适配器集成由模型上下文协议（MCP）服务器暴露的工具，并保留包括 `$defs` 子 schema 在内的复杂 JSON schema [tests/mcp_sse_client_test.py:45-67]()。

### 连接模式、名称前缀与运行时请求头
`MCPClient` 以两种模式管理底层传输会话：
1. **有状态**：通过显式的 `connect()` 和 `close()` 调用维持持久连接 [src/agentscope/mcp/_mcp_client.py:38-39]()。
2. **无状态**：为每个请求实例化临时连接 [src/agentscope/mcp/_mcp_client.py:39-40]()。

来自 MCP 服务器的工具名称会加上前缀以避免冲突（例如 `mcp__{name}__{tool}`）[tests/mcp_sse_client_test.py:93]()。此外，`MCPClient` 支持通过 `set_runtime_headers()` 实时更新运行时请求头，从而无需重新实例化客户端配置即可修改认证上下文或路由请求头 [src/agentscope/mcp/_mcp_client.py:141](), [tests/mcp_runtime_headers_test.py:76-86]()。

Diagram: MCP Protocol Integration and Execution Flow
```mermaid
graph TD
    subgraph NaturalLanguageSpace
        ToolName["ToolName_mcp__server__tool"]
        ToolArgs["ToolArgumentsPayload"]
    end

    subgraph CodeEntitySpace
        MCPC[MCPClient]
        SDKC["mcp.ClientSession"]
        Conf["StdioMCPConfig_or_HttpMCPConfig"]
        Toolkit["Toolkit.call_tool"]
    end

    MCPC -->|"manages"| SDKC
    MCPC -->|"configured_by"| Conf
    Toolkit -->|"invokes"| ToolName
    ToolName -->|"passes"| ToolArgs
    SDKC -->|"executes_with"| ToolArgs
```
Sources: [src/agentscope/mcp/_mcp_client.py:32-142](), [tests/mcp_sse_client_test.py:85-110](), [tests/mcp_runtime_headers_test.py:76-86]()

---

## 状态注入与预置参数

工具可以在注册时配置预置关键字参数，这些参数会自动注入到每次调用中，而不会在 LLM 的工具 schema 中暴露。

当 `is_state_injected=True` 时，智能体运行时的 `AgentState`（包括工具上下文和已激活分组）会通过 `_agent_state` 参数自动传递给工具方法 [src/agentscope/state/_state.py:32-45](), [src/agentscope/tool/_adapters.py:65]()。例如，诸如 `Read`、`Write` 和 `Edit` 之类的文件系统工具利用 `AgentState.tool_context` 来管理文件缓存，并采用 LRU 淘汰和修改时间检查 [src/agentscope/state/_state.py:32-154]()。

Sources: [src/agentscope/tool/_adapters.py:39-116](), [src/agentscope/state/_state.py:32-154]()

---

## ToolResponse 与 ToolChunk 流式模型

AgentScope 对工具执行采用基于分块的流式模型，支持实时进度报告和增量输出投递 [src/agentscope/tool/_response.py:28-70]()。

1. **`ToolChunk`**：表示执行输出的增量片段，包含部分 `TextBlock` 或 `DataBlock` 项、执行状态（默认为 `RUNNING`）以及 `is_last` 布尔标志 [src/agentscope/tool/_response.py:28-48]()。
2. **`ToolResponse`**：表示从所有分块收集而来的最终聚合结果 [src/agentscope/tool/_response.py:51-73]()。

`ToolResponse.append_chunk()` 方法会合并传入的分块，累积文本块，并通过 `_merge_base64_chunks` 安全地合并 base64 编码的二进制分块，而不会破坏填充 [src/agentscope/tool/_response.py:13-26](), [src/agentscope/tool/_response.py:74-134]()。

Diagram: Streaming Tool Execution and Chunk Aggregation
```mermaid
sequenceDiagram
    participant A as "AgentReActLoop"
    participant TK as "Toolkit.call_tool"
    participant T as "ToolBase.call"
    participant R as "ToolResponse"
    
    A->>TK: "ToolCallBlock"
    TK->>T: "InvokeTool"
    T-->>TK: "YieldToolChunk_StateRunning"
    TK-->>A: "YieldToolChunkToUI"
    TK->>R: "append_chunk_chunk1"
    T-->>TK: "YieldToolChunk_IsLastTrue"
    TK-->>A: "YieldToolChunkToUI"
    TK->>R: "append_chunk_chunk2"
    Note over R: "MergeBlocksViaAppendChunk"
    TK-->>A: "YieldToolResponseFinal"
```
Sources: [src/agentscope/tool/_response.py:13-170](), [tests/toolkit_test.py:193-247]()

---
