# 工作区系统

**工作区系统**为智能体提供隔离、持久且可管理的执行环境 [src/agentscope/workspace/_base.py:5-10]()。它将底层存储与计算后端——无论是本地文件系统、Docker 容器还是云沙箱——抽象为统一接口 [src/agentscope/workspace/_base.py:12-20]()。该系统确保智能体为其数据、技能和工具保持一致的执行上下文，同时提供卸载大型上下文块并降低 LLM token 开销的机制 [src/agentscope/workspace/_base.py:5-10]()。

### 系统架构

工作区系统的架构建立在三大支柱之上：
1. **发现**：为智能体提供对工具、模型上下文协议（MCP）服务器和可复用技能的访问 [src/agentscope/workspace/_base.py:7-10]()。
2. **沙箱化执行**：通过 `BackendBase` 实现在隔离边界内执行代码和文件操作 [src/agentscope/tool/_builtin/_backend.py:8-20]()，[src/agentscope/workspace/_base.py:32-35]()。
3. **持久化与卸载**：在标准化的文件系统布局中管理会话状态、技能分区和已卸载的多模态负载 [src/agentscope/workspace/_base.py:33-43]()。

来源：[src/agentscope/workspace/_base.py:5-43]()，[src/agentscope/tool/_builtin/_backend.py:8-20]()

#### 工作区类层次结构

下图将自然语言的架构概念与具体代码实体连接起来，把抽象的工作区定义映射到其实现文件和类。

**工作区后端类映射**
```mermaid
classDiagram
    class WorkspaceBase["WorkspaceBase"] {
        <<abstract>>
        +workspace_id: str
        +is_alive: bool
        +initialize()*
        +close()*
        +list_tools()
        +list_mcps()
        +list_skills()
        +offload_context()
    }
    class LocalWorkspace["LocalWorkspace"] {
        +workdir: str
        -_backend: LocalBackend
        +list_tools()
        +initialize()
    }
    class SandboxedWorkspaceBase["SandboxedWorkspaceBase"] {
        +workdir: str
        +gateway_port: int
        -_gateway: GatewayClient
        +_provision_backend()*
        +_teardown_backend()*
    }
    class DockerWorkspace["DockerWorkspace"] {
        +host_workdir: str
        -_backend: DockerBackend
    }
    class E2BWorkspace["E2BWorkspace"] {
        +api_key: str
        -_backend: E2BBackend
    }
    class K8sWorkspace["K8sWorkspace"] {
        +namespace: str
        -_backend: K8sBackend
    }
    class DaytonaWorkspace["DaytonaWorkspace"] {
        +api_key: str
        -_backend: DaytonaBackend
    }
    class BubblewrapWorkspace["BubblewrapWorkspace"] {
        +host_workdir: str
        -_backend: BubblewrapBackend
    }
    class AppleContainerWorkspace["AppleContainerWorkspace"] {
        +base_image: str
        -_backend: AppleContainerBackend
    }
    class OpenSandboxWorkspace["OpenSandboxWorkspace"] {
        +sandbox_id: str
        -_backend: OpenSandboxBackend
    }

    WorkspaceBase <|-- LocalWorkspace
    WorkspaceBase <|-- SandboxedWorkspaceBase
    SandboxedWorkspaceBase <|-- DockerWorkspace
    SandboxedWorkspaceBase <|-- E2BWorkspace
    SandboxedWorkspaceBase <|-- K8sWorkspace
    SandboxedWorkspaceBase <|-- DaytonaWorkspace
    SandboxedWorkspaceBase <|-- BubblewrapWorkspace
    SandboxedWorkspaceBase <|-- AppleContainerWorkspace
    SandboxedWorkspaceBase <|-- OpenSandboxWorkspace
```
来源：[src/agentscope/workspace/_base.py:12-26]()，[src/agentscope/workspace/_local_workspace.py:65-75]()，[src/agentscope/workspace/_sandboxed_base.py:38-50]()

---

### 核心组件

#### 5.1 WorkspaceBase 与 LocalWorkspace
`WorkspaceBase` 类确立了基础生命周期契约（`initialize`、`close`、`reset`）和资源发现 API [src/agentscope/workspace/_base.py:21-26]()。`LocalWorkspace` 是默认实现，负责管理结构化的主机目录 [src/agentscope/workspace/_local_workspace.py:65-75]()。它将内容组织到 `data/`（用于多模态资产）、`skills/`（用于智能体可编辑的技能分区）和 `sessions/`（用于压缩的上下文日志）中 [src/agentscope/workspace/_local_workspace.py:67-74]()。文件操作直接通过绑定的 `LocalBackend` 执行 [src/agentscope/workspace/_local_workspace.py:127]()。`LocalWorkspace` 还根据操作系统处理 shell 工具在 `Bash` 和 `PowerShell` 之间的动态切换 [src/agentscope/workspace/_local_workspace.py:141-154]()。技能管理包括将旧的技能布局迁移到种子模板，并使用该模板装备智能体分区 [src/agentscope/workspace/_local_workspace.py:184-193]()，[src/agentscope/workspace/_base.py:117-159]()。

详情请参见 [WorkspaceBase 与 LocalWorkspace](#5.1)。

来源：[src/agentscope/workspace/_base.py:21-26]()，[src/agentscope/workspace/_local_workspace.py:65-127]()，[src/agentscope/workspace/_local_workspace.py:141-154]()，[src/agentscope/workspace/_local_workspace.py:184-193]()，[src/agentscope/workspace/_base.py:117-159]()

#### 5.2 Docker、E2B、K8s、Daytona、OpenSandbox、Bubblewrap 和 AppleContainer 工作区
为了实现更严格的隔离，容器化与云沙箱化后端继承自 `SandboxedWorkspaceBase` [src/agentscope/workspace/_sandboxed_base.py:38-50]()。这些后端运行沙箱内的 MCP 网关，由 `GatewayClient` 编排，以实现安全的工具路由和 MCP 执行 [src/agentscope/workspace/_sandboxed_base.py:15-17]()。支持的沙箱化实现包括 `DockerWorkspace`、`E2BWorkspace`、`K8sWorkspace`、`DaytonaWorkspace`、`OpenSandboxWorkspace`、`BubblewrapWorkspace` 和 `AppleContainerWorkspace` [src/agentscope/workspace/__init__.py:8-14]()。`SandboxedWorkspaceBase` 定义了网关路径相关属性，例如 `_gateway_venv`、`_gateway_python`、`_gateway_script`、`_gateway_log` 和 `_glob_helper_path` [src/agentscope/workspace/_sandboxed_base.py:74-112]()。子类必须实现 `_provision_backend`、`_teardown_backend`，并可选实现 `_bootstrap_commands` [src/agentscope/workspace/_sandboxed_base.py:146-170]()。

详情请参见 [Docker、E2B、K8s、Daytona、OpenSandbox、Bubblewrap 和 AppleContainer 工作区](#5.2)。

来源：[src/agentscope/workspace/_sandboxed_base.py:38-50]()，[src/agentscope/workspace/__init__.py:8-14]()，[src/agentscope/workspace/_sandboxed_base.py:74-112]()，[src/agentscope/workspace/_sandboxed_base.py:146-170]()

#### 5.3 工作区管理器
工作区管理器负责多租户应用中工作区实例的供应、生命周期管理和资源清理。它们通过 `IsolationPolicy`（例如 `PER_AGENT` 或 `PER_SESSION`）强制执行隔离策略，以保证正确的会话重新附加 [src/agentscope/app/workspace_manager/_base.py:5-15]()。诸如 `LocalWorkspaceManager` 和 `DockerWorkspaceManager` 之类的具体管理器为 TTL 和空闲清扫提供应用层钩子 [src/agentscope/app/workspace_manager/__init__.py:5-17]()。会话服务与 `WorkspaceManagerBase` 交互，以管理并清除已删除会话的工作区状态 [src/agentscope/app/workspace_manager/_base.py:5-22]()。

详情请参见 [工作区管理器](#5.3)。

来源：[src/agentscope/app/workspace_manager/_base.py:5-22]()，[src/agentscope/app/workspace_manager/__init__.py:5-17]()

---

### 集成流程

下面的时序图将运行时操作与代码库中的特定方法和模块关联起来，把概念性的执行流程连接到具体代码符号。

**智能体-工作区交互时序**
```mermaid
sequenceDiagram
    participant Agent["Agent"]
    participant Workspace["WorkspaceBase"]
    participant Gateway["GatewayClient"]
    participant Backend["BackendBase"]

    Agent->>Workspace: "initialize()"
    Workspace->>Backend: "exec_shell(provision)"
    Agent->>Workspace: "list_mcps(agent_id, session_id)"
    Workspace-->>Agent: "list[MCPClient]"
    Agent->>Workspace: "offload_context(session_id, msgs)"
    Workspace->>Backend: "write_file(sessions/{id}/context.jsonl)"
    Note over Agent, Backend: "Tool Execution (Sandboxed)"
    Agent->>Workspace: "call_tool(mcp_tool)"
    Workspace->>Gateway: "exec_request(POST /tools)"
    Gateway->>Backend: "exec_shell(python3 -c _mcp_gateway_app.py)"
    Backend-->>Agent: "ToolChunk"
```
来源：[src/agentscope/workspace/_base.py:21-26]()，[src/agentscope/workspace/_sandboxed_base.py:174-208]()，[src/agentscope/workspace/_local_workspace.py:141-162]()，[src/agentscope/workspace/_base.py:450-452]()

### 后端汇总表

| 特性 | `LocalWorkspace` | `DockerWorkspace` | `E2BWorkspace` | `K8sWorkspace` | `DaytonaWorkspace` | `OpenSandboxWorkspace` | `BubblewrapWorkspace` | `AppleContainerWorkspace` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **隔离** | 进程级（低） | 容器级（高） | 云沙箱（最高） | 集群级（高） | 云沙箱（高） | 云沙箱（高） | 命名空间级（中） | macOS 虚拟机级（高） |
| **后端** | `LocalBackend` | `DockerBackend` | `E2BBackend` | `K8sBackend` | `DaytonaBackend` | `OpenSandboxBackend` | `BubblewrapBackend` | `AppleContainerBackend` |
| **持久化** | 本地目录 | 绑定挂载卷 | 暂停/恢复会话 | PVC | 暂停/恢复会话 | 暂停/恢复会话 | 主机目录 | 基于 TTL 的缓存 |
| **网关** | 不适用（直接） | `GatewayClient` | `GatewayClient` | `GatewayClient` | `GatewayClient` | `GatewayClient` | `GatewayClient` | `GatewayClient` |

来源：[src/agentscope/workspace/_base.py:12-19]()，[src/agentscope/workspace/_local_workspace.py:67-74]()，[src/agentscope/workspace/__init__.py:18-35]()

---
