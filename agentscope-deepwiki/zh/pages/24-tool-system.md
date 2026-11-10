# 工具系统

工具系统为 AgentScope 中工具函数的注册、管理和执行提供了基础设施。它使智能体能够通过 Python 函数、模型上下文协议（MCP）服务器和智能体技能来扩展自身能力。该系统支持通过分组动态激活工具、从文档字符串提取 schema，以及为同步和异步工具提供统一的执行流水线 [src/agentscope/tool/_toolkit.py:66-86]()。

**核心能力：**
- **多来源注册**：支持 Python 函数、MCP 客户端和技能目录 [src/agentscope/tool/_toolkit.py:88-115]()。
- **层次化组织**：通过 `ToolGroup` 实现工具分组，并支持在运行时激活/停用 [src/agentscope/tool/_toolkit.py:127-142]()。
- **统一执行**：使用 `Toolkit.call_tool()` 为同步/异步函数和生成器提供统一接口。
- **Schema 管理**：自动从文档字符串和 Pydantic 模型生成 JSON schema，包括为嵌套结构保留 `$defs` [src/agentscope/tool/_base.py:29-40]()。
- **元工具**：为智能体提供管理自身工具集的内置工具，例如 `ResetTools` [src/agentscope/tool/_builtin/_meta.py:21-47]() 和 `SkillViewer` [src/agentscope/tool/_builtin/_skill.py]()。
- **MCP 集成**：通过 `MCPClient` 原生支持连接 MCP 服务器，支持 Stdio、SSE 和 streamable-HTTP 传输方式 [src/agentscope/tool/_toolkit.py:144-151]()。

本页提供架构层面的总览。详细内容请参阅子页面：
- **[工具包核心架构](#4.1)**：`Toolkit` 类、`RegisteredTool` 数据结构、通过 `_json_loads_with_repair` 修复 schema，以及分组管理。
- **[工具注册与适配器](#4.2)**：`FunctionTool` 和 `MCPTool` 适配器、schema 提取、状态注入，以及 `ToolBase` 抽象 [src/agentscope/tool/_base.py:100-120]()。
- **[内置工具与技能](#4.3)**：标准工具（`Bash`、`Read`、`Write` 等）以及 `SKILL.md` 技能系统 [src/agentscope/tool/_builtin/__init__.py:4-20]()。
- **[MCP 集成](#4.4)**：使用 `MCPClient` 连接模型上下文协议服务器的模式。

Sources: [src/agentscope/tool/_toolkit.py:66-170](), [src/agentscope/tool/_base.py:29-120](), [src/agentscope/tool/_builtin/__init__.py:4-20](), [src/agentscope/tool/_builtin/_meta.py:21-47]()

## 工具包核心架构

工具系统以 `Toolkit` 类为中心，由它负责注册、存储、schema 生成和执行 [src/agentscope/tool/_toolkit.py:66-86]()。它在“自然语言空间”（LLM 在其中按名称和描述选择工具）与“代码实体空间”（Python 可调用对象和 MCP 端点所在之处）之间架起桥梁。

Title: "Toolkit Registration bridging Natural Language Space and Code Entity Space"
```mermaid
graph TB
    subgraph "Natural Language Space"
        NL_Tool["ToolNameAndDescription"]
        NL_Schema["JSONSchemaParameters"]
    end

    subgraph "Code Entity Space"
        Toolkit_Class["Toolkit"]
        ToolGroup_Class["ToolGroup"]
        RegisteredTool_Class["RegisteredTool"]
        ToolBase_Class["ToolBase"]
    end

    NL_Tool --> Toolkit_Class
    Toolkit_Class --> ToolGroup_Class
    ToolGroup_Class --> RegisteredTool_Class
    RegisteredTool_Class --> ToolBase_Class
    ToolBase_Class --> NL_Schema
```

关于 `Toolkit` 类、`RegisteredTool`、分组激活、JSON 参数修复和流式执行流水线的详细信息，请参阅[工具包核心架构](#4.1)。

Sources: [src/agentscope/tool/_toolkit.py:66-170]()

## 工具注册与适配器

AgentScope 中的工具通过 `ToolBase` 基类进行抽象 [src/agentscope/tool/_base.py:100-101]()，并通过 `FunctionTool` 和 `MCPTool` 从多种来源进行适配。这些适配器负责处理文档字符串解析、Pydantic schema 提取和状态注入（`is_state_injected`）[src/agentscope/tool/_base.py:117-120]()。中间件通过 `ToolMiddlewareBase` 实现洋葱式包裹模式 [src/agentscope/tool/_base.py:42-50]()。

Title: "Tool Execution bridging Natural Language Space and Code Entity Space"
```mermaid
graph TB
    subgraph "Natural Language Space"
        ModelCall["ToolCallBlock_JSONInput"]
    end

    subgraph "Code Entity Space"
        FunctionTool_Class["FunctionTool"]
        MCPTool_Class["MCPTool"]
        ToolBase_Class["ToolBase"]
        ToolChunk_Class["ToolChunk"]
    end

    ModelCall --> FunctionTool_Class
    ModelCall --> MCPTool_Class
    FunctionTool_Class --> ToolBase_Class
    MCPTool_Class --> ToolBase_Class
    ToolBase_Class --> ToolChunk_Class
```

关于 schema 提取、预置参数、状态注入以及 `ToolResponse`/`ToolChunk` 流式传输的详细信息，请参阅[工具注册与适配器](#4.2)。

Sources: [src/agentscope/tool/_base.py:42-120]()

## 内置工具与技能

AgentScope 提供了一套全面的内置工具，用于系统和文件操作，例如 `Bash`、`Read`、`Write`、`Edit`、`Grep`、`Glob`、`PowerShell` 和 `AskUser` [src/agentscope/tool/_builtin/__init__.py:4-20]()。`AskUser` 工具是一个外部工具，这意味着它的执行由外部实体（例如 UI）处理，而不是由智能体直接执行 [src/agentscope/tool/_builtin/_ask_user.py:166-173]()。诸如 `ResetTools` [src/agentscope/tool/_builtin/_meta.py:21-47]() 和 `SkillViewer` 之类的元工具，允许智能体自行管理工具分组并查看已加载的 markdown 技能。

关于内置工具、后端（`LocalBackend`）和技能加载器架构的详细信息，请参阅[内置工具与技能](#4.3)。

Sources: [src/agentscope/tool/_builtin/__init__.py:4-39](), [src/agentscope/tool/_builtin/_meta.py:21-47](), [src/agentscope/tool/_builtin/_ask_user.py:166-173]()

## MCP 集成

`Toolkit` 支持模型上下文协议（MCP），以连接外部工具服务器 [src/agentscope/tool/_toolkit.py:67-86]()。它使用 `MCPClient` [src/agentscope/tool/_toolkit.py:144-151]() 连同传输配置来管理有状态和无状态连接。

关于 MCP 客户端、连接作用域、传输方式和工具名称前缀的详细信息，请参阅 [MCP 集成](#4.4)。

Sources: [src/agentscope/tool/_toolkit.py:67-151]()

---
