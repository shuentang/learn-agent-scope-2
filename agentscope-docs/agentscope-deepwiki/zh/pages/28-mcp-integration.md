# MCP 集成

本页详细介绍 AgentScope 与模型上下文协议（MCP）的原生集成，使智能体能够通过标准 `stdio` 和 HTTP/SSE 传输方式，访问托管在符合 MCP 规范的服务器上的外部工具和数据源。

---

## 1. 概述与架构

MCP 将 LLM 智能体框架与具体的工具实现解耦。AgentScope 通过 `MCPClient` 抽象集成 MCP，由它协调传输连接的完整生命周期、配置校验、工具发现、运行时请求头以及严格的名称前缀 [src/agentscope/mcp/_mcp_client.py:32-79]()。

### 自然语言到代码实体的映射：初始化与发现

下图将用户关于 MCP 客户端设置和工具发现的高层意图，映射到代码库中相应的类和方法。

**Diagram: MCP Client Initialization and Tool Discovery Flow**
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        IntentSetup["Configure and connect to local filesystem MCP server"]
        IntentList["Discover and filter tools exposed by MCP server"]
    end

    subgraph "CodeEntitySpace"
        MCPClient["MCPClient"]
        StdioConfig["StdioMCPConfig"]
        ClientSession["ClientSession"]
        Toolkit["Toolkit"]
        ToolGroup["ToolGroup"]
    end

    IntentSetup -- "instantiates" --> MCPClient
    MCPClient -- "validates config" --> StdioConfig
    MCPClient -- "opens session" --> ClientSession
    IntentList -- "registers into" --> Toolkit
    Toolkit -- "contains" --> ToolGroup
    ToolGroup -- "manages" --> MCPClient
```
Sources: [src/agentscope/mcp/_mcp_client.py:32-111](), [src/agentscope/tool/_toolkit.py:66-135]()

---

## 2. 配置类与校验

`MCPClient` 通过 Pydantic 判别字段（`mcp_config`）接受两种具体的配置 schema [src/agentscope/mcp/_mcp_client.py:106-111]()：

- **`StdioMCPConfig`**：配置本地子进程通信，需要可执行的 `command` 和参数 [src/agentscope/mcp/_config.py]()。
- **`HttpMCPConfig`**：通过目标 `url` 以及可选的请求头/超时，配置基于 HTTP 的服务器发送事件（SSE）或 Streamable-HTTP 端点 [src/agentscope/mcp/_config.py]()。

在 Pydantic 模型初始化后（`model_post_init`）阶段，`MCPClient` 会执行严格的校验检查 [src/agentscope/mcp/_mcp_client.py:152-187]()：
1. **名称格式约束**：客户端 `name` 必须匹配 `^[a-zA-Z0-9_-]+$`，以确保符合 LLM 工具调用提供商的要求 [src/agentscope/mcp/_mcp_client.py:155-161]()。
2. **传输规则**：基于 Stdio 的 MCP 客户端必须有状态（`is_stateful=True`），否则抛出 `ValueError` [src/agentscope/mcp/_mcp_client.py:163-167]()。
3. **工具过滤**：校验 `enable_tools` 和 `disable_tools` 列表的完整性 [src/agentscope/mcp/_mcp_client.py:169-186]()。

Sources: [src/agentscope/mcp/_mcp_client.py:32-187]()

---

## 3. 有状态与无状态连接及重连

`MCPClient` 以两种不同的连接模式运行，由 `is_stateful` 属性决定 [src/agentscope/mcp/_mcp_client.py:97-105]()：

- **有状态连接**：需要显式调用 `connect()` 和 `close()` 管理生命周期。它们维护一个持久的 `ClientSession`，底层由 `AsyncExitStack` 和活动传输流支撑 [src/agentscope/mcp/_mcp_client.py:38-44]()。
- **无状态连接**：跳过显式的 `connect()` 调用，在每次单独的工具执行或工具列表请求时动态启动临时传输会话 [src/agentscope/mcp/_mcp_client.py:39-41]()。

### 重连与传输生命周期

有状态 MCP 传输是一次性资源，在关闭或遇到异常后无法重新进入 [tests/mcp_client_reconnect_test.py:14-35]()。当在 `close()` 之后调用 `connect()` 时，`MCPClient` 会丢弃已耗尽的传输并初始化一个全新的底层实例 [tests/mcp_client_reconnect_test.py:121-151]()。失败或被取消的连接尝试会通过 `AsyncExitStack` 调用清理处理器，以确保资源被完全回收 [tests/mcp_client_reconnect_test.py:52-74]()。

Sources: [src/agentscope/mcp/_mcp_client.py:32-44](), [tests/mcp_client_reconnect_test.py:14-194]()

---

## 4. 运行时请求头与工具名称前缀

### 运行时请求头

在多租户或凭据轮换的环境中，认证请求头（例如 OAuth 或 bearer token）必须能够在不销毁客户端实例的情况下更新。`MCPClient` 提供 `set_runtime_headers()`，用于动态覆盖或清除活动 HTTP 客户端上的请求头 [src/agentscope/mcp/_mcp_client.py:48-50](), [tests/mcp_runtime_headers_test.py:60-88]()。这些运行时请求头会尊重保留的 HTTP 请求头（`connection`、`content-length`、`host`、`transfer-encoding`），并允许按请求设置的传输请求头具有更高优先级 [src/agentscope/mcp/_mcp_client.py:83-91](), [tests/mcp_runtime_headers_test.py:139-155]()。

### 工具名称前缀

为消除多个 MCP 服务器或本地工具聚合到单个 `Toolkit` 时的命名冲突，`MCPClient` 会以严格的命名空间格式暴露工具名称：`mcp__{mcp_name}__{tool_name}` [src/agentscope/tool/_adapters.py:51-55](), [tests/mcp_sse_client_test.py:89-93]()。

### 自然语言到代码实体的映射：运行时请求头与命名空间

**Diagram: Runtime Header Update and Namespaced Tool Execution Flow**
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        IntentHeader["Update bearer authentication header at runtime"]
        IntentExec["Execute tool call across namespaced MCP client"]
    end

    subgraph "CodeEntitySpace"
        Client["MCPClient"]
        SetHeaders["set_runtime_headers"]
        Toolkit["Toolkit"]
        ToolAdapter["GatewayMCPTool"]
    end

    IntentHeader -- "invokes method" --> Client
    Client --> SetHeaders
    IntentExec -- "dispatches via" --> Toolkit
    Toolkit -- "routes to" --> ToolAdapter
    ToolAdapter -- "uses prefix" --> Client
```
Sources: [src/agentscope/mcp/_mcp_client.py:32-51](), [src/agentscope/tool/_adapters.py:51-55](), [src/agentscope/workspace/_gateway_client.py:57-118](), [tests/mcp_runtime_headers_test.py:60-88]()

---

## 5. Toolkit 集成与网关代理

当 MCP 客户端被注册到 `Toolkit` 中时（无论是直接注册还是通过 `ToolGroup` 注册），工具包都会在提取工具 schema 或执行工具之前，校验任何有状态的 MCP 客户端是否已连接 [src/agentscope/tool/_toolkit.py:93-152]()。

此外，在沙箱环境中，MCP 连接会通过容器网关模块（`GatewayClient`、`GatewayMCPClient` 和 `GatewayMCPTool`）进行代理，以通过环回 shell 通信（`exec_shell`）安全地执行请求，而不会将宿主网络暴露给不可信的子进程 [src/agentscope/workspace/_gateway_client.py:5-22]()。

Sources: [src/agentscope/tool/_toolkit.py:93-152](), [src/agentscope/workspace/_gateway_client.py:5-189]()

---
