# 扩展 AgentScope

## 目的与范围

本文为扩展 AgentScope 提供全面的开发者指南。框架采用模块化架构设计，允许开发者自定义核心组件，包括工具、中间件、模型提供商、工作区后端、存储后端、Hub 提供商和通道。

Sources: `[src/agentscope/__init__.py:1-22]()`

---

## 扩展原则与指南

为保持核心轻量并确保高质量，所有扩展必须遵循以下基本原则：

1.  **惰性导入原则**：未包含在基础依赖中的第三方依赖（例如提供商特定的 SDK 或数据库驱动）**必须**在方法内使用处导入，而不是在模块顶层导入。对于基类和工厂，使用注册表模式（例如 `CredentialFactory`）来延迟加载。
2.  **封装标准**：`src/agentscope` 下的所有 Python 文件都应以开头的下划线（`_`）命名，公共暴露必须通过包的 `__init__.py` 文件显式控制。内部类和辅助方法也必须以下划线为前缀。

Sources: `[src/agentscope/__init__.py:1-22]()`, `[src/agentscope/credential/_factory.py:20-120]()`

---

## 自定义工具（`ToolBase`）

创建自定义工具需要继承 `ToolBase`。与简单的函数适配器不同，`ToolBase` 子类支持复杂的状态管理、自定义参数校验和细粒度的权限逻辑。

### 实现要求
-   **`check_permissions`**：评估工具调用在活动 `PermissionEngine` 规则下是否可安全运行。
-   **`call`**：主要执行逻辑的重写点。它产出或返回 `ToolChunk` 或 `ToolResponse` 对象。
-   **状态注入**：如果启用了 `is_state_injected`，工具在执行期间会接收实时的智能体上下文。

标题："工具执行与权限流程"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        LLM["LLM reasoning"] -->|generates| ToolCall["ToolCallBlock<br/>(name, arguments)"]
    end
    
    subgraph "CodeEntitySpace"
        Agent["Agent.reply()"] -->|invokes| Toolkit["Toolkit.call_tool()"]
        Toolkit -->|calls| CheckPerm["ToolBase.check_permissions()"]
        CheckPerm -->|returns| Decision["PermissionDecision"]
        
        Decision -->|ALLOW| Exec["ToolBase.call()"]
        Decision -->|ASK| HITL["RequireUserConfirmEvent"]
        
        Exec -->|yields| Result["ToolChunk"]
    end
    
    Result -->|aggregated to| TResultBlock["ToolResultBlock"]
    TResultBlock -->|appended to| AgentContext["Agent.context"]
```

Sources: `[scripts/model_examples/README.md:1-194]()`

---

## 自定义中间件（`MiddlewareBase`）

中间件使用洋葱模式，在智能体生命周期的关键执行点提供拦截机制。

### 智能体中间件钩子
-   **`on_reply`**：拦截整个回复过程。
-   **`on_reasoning`**：拦截推理与模型调用阶段。
-   **`on_acting`**：拦截单个工具调用的执行。
-   **`on_model_call`**：拦截原始模型 API 调用。
-   **`on_system_prompt`**：转换系统提示词字符串。
-   **`on_check_permission`**：拦截工具调用的权限评估。
-   **`on_compress_context`**：拦截上下文压缩工作流。

Sources: `[src/agentscope/__init__.py:1-22]()`

---

## 自定义模型提供商

添加新的 LLM 提供商需要实现凭据模型、聊天模型客户端和消息格式化器。自定义凭据通过 `CredentialFactory` 注册。

### 需要实现的组件
1.  **`CredentialBase` 子类**：承载认证信息、API 密钥和基础 URL（例如 `MiniMaxCredential`）`[src/agentscope/credential/_minimax.py:17-42]()`。
2.  **`CredentialFactory` 注册**：使用 `CredentialFactory.register_credential()` 注册自定义凭据，使其出现在动态 UI 模式中 `[src/agentscope/credential/_factory.py:63-76]()`。
3.  **`ChatModelBase` 子类**：实现提供商 API 客户端包装，管理流式传输和工具调用 `[src/agentscope/model/__init__.py:4-38]()`。
4.  **`FormatterBase` 子类**：将框架标准的 `Msg` 块转换为提供商特定的请求结构 `[src/agentscope/formatter/__init__.py:4-51]()`。

标题："模型提供商实体关联"
```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        Prompt["SystemPrompt + ConversationHistory"]
    end
    
    subgraph "CodeEntitySpace"
        Cred["CredentialBase<br/>(e.g. MiniMaxCredential)"]
        Fact["CredentialFactory"]
        Format["FormatterBase<br/>(e.g. MiniMaxChatFormatter)"]
        Model["ChatModelBase<br/>(e.g. MiniMaxChatModel)"]
    end
    
    Prompt --> Format
    Format --> Model
    Cred -->|registered in| Fact
    Fact -.->|supplies auth to| Model
```

Sources: `[src/agentscope/credential/_factory.py:20-121]`, `[src/agentscope/credential/_minimax.py:17-43]`, `[src/agentscope/model/__init__.py:4-38]`, `[src/agentscope/formatter/__init__.py:4-51]`

---

## 自定义工作区后端（`WorkspaceBase`）

工作区为安全运行工具和解释代码提供沙箱化执行环境。AgentScope 支持 Local、Docker、Kubernetes、Daytona、OpenSandbox、AppleContainer 和 Bubblewrap 等后端。

### 核心架构与网关垫片
沙箱化工作区依赖一个容器侧网关垫片（`_gateway_shim.py`），它通过回环管道使用标准 JSON 信封进行通信，使主机侧工作区管理器（例如 `AppleContainerWorkspaceManager`、`DockerWorkspaceManager`）能够安全地执行命令和管理生命周期 `[src/agentscope/workspace/_gateway_shim.py:1-96]`, `[src/agentscope/app/workspace_manager/__init__.py:5-30]`。

标题："工作区管理与网关架构"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserReq["Execution Instruction"]
    end

    subgraph "CodeEntitySpace"
        Mgr["WorkspaceManagerBase<br/>(e.g. AppleContainerWorkspaceManager)"] -->|provisions| WS["WorkspaceBase<br/>(e.g. AppleContainerWorkspace)"]
        WS -->|spawns via exec_shell| Shim["_gateway_shim.py"]
        Shim -->|HTTP loopback| Gateway["Sandbox Gateway Server"]
    end

    UserReq --> Mgr
```

Sources: `[src/agentscope/workspace/__init__.py:5-35]`, `[src/agentscope/workspace/_gateway_shim.py:1-96]`, `[src/agentscope/app/workspace_manager/__init__.py:5-30]`, `[tests/workspace_manager_applecontainer_test.py:38-195]`

---

## 自定义存储后端（`StorageBase`）

存储后端负责多租户智能体服务层的持久化。

### 实现要求
-   **`StorageBase` 接口**：自定义存储后端必须为智能体记录、会话、团队和调度器日志实现异步 CRUD 操作。
-   **依赖隔离**：数据库驱动（例如 `redis` 或 `sqlalchemy`）必须在存储方法或连接工厂内部惰性导入，以避免在轻量客户端安装中产生强制依赖。

Sources: `[src/agentscope/__init__.py:1-22]()`

---

## 自定义 Hub 提供商（`HubBase`）

Hub 子系统支持浏览和安装远程资源。

### 接口扩展
-   **`MCPHubBase`**：为自定义模型上下文协议（MCP）注册表实现。
-   **`SkillHubBase`**：为自定义技能和工具仓库实现。
-   **安装流程**：安装的包会注册到用户资源注册表，并绑定到活动的 `Workspace` 会话。

Sources: `[src/agentscope/__init__.py:1-22]()`

---

## 自定义通道（`ChannelBase`）

通道支持与外部消息平台（例如飞书、Discord、钉钉）进行双向集成。

### 实现要求
-   **`ChannelBase` 子类**：实现消息接收和发送方法。
-   **事件处理**：处理 `ChannelEvent` 消息并与 `ChannelGateway` 对接。
-   **路由配置**：利用 `RoutingConfig` 和 `ChannelBinding` 结构，将传入的平台事件映射到目标智能体会话。
-   **工作进程隔离**：通道在进程外的工作进程中运行，以可靠地处理持久 WebSocket 连接或 webhook 回调。

Sources: `[src/agentscope/__init__.py:1-22]()`

---
