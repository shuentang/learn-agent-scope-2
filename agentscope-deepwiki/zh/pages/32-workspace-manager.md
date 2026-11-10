# 工作区管理器

工作区管理器子系统（位于 `src/agentscope/app/workspace_manager/`）充当 AgentScope 2.0 应用层内沙箱化执行环境（`WorkspaceBase`）的生命周期编排器。它为服务层提供统一的、与后端无关的接口，用于供应、缓存、预热和清理承载工具、技能及模型上下文协议（MCP）服务器的环境。

来源：[src/agentscope/app/workspace_manager/__init__.py:1-30]()，[src/agentscope/app/workspace_manager/_base.py:1-40]()

---

## WorkspaceManagerBase 与 IsolationPolicy

该架构实现管理器-工作器模式，其中 `WorkspaceManagerBase` 的具体子类管理沙箱化工作区的集合 [src/agentscope/app/workspace_manager/_base.py:28-40]()。

`IsolationPolicy` 配置枚举决定当请求未指定显式 `workspace_id` 时如何分配工作区标识符：
* `PER_SESSION`：按聊天会话隔离工作区 [src/agentscope/app/workspace_manager/_base.py:18-26]()。
* `PER_AGENT`：按单个智能体实例隔离工作区 [src/agentscope/app/workspace_manager/_base.py:18-26]()。
* `PER_USER`：按用户标识符隔离工作区 [src/agentscope/app/workspace_manager/_base.py:18-26]()。

当在没有显式 `workspace_id` 的情况下调用 `get_workspace()` 时，管理器会根据活动的 `IsolationPolicy` 通过 `assign_workspace_id()` 分配稳定标识符 [src/agentscope/app/workspace_manager/_base.py:83-125]()。

来源：[src/agentscope/app/workspace_manager/_base.py:18-40]()，[src/agentscope/app/workspace_manager/_base.py:83-125]()

---

## 具体工作区管理器

AgentScope 提供多个针对不同本地和云端执行后端定制的具体管理器。每个管理器都暴露统一的公共接口（`get_workspace()`、`close()`、`close_all()`），因此像 `ChatService` 这样的上层无需根据后端类型进行分支 [src/agentscope/app/workspace_manager/_docker_workspace_manager.py:4-7]()。

### LocalWorkspaceManager
管理直接映射到主机文件系统目录的 `LocalWorkspace` 实例，使用以 `workspace_id` 为键的基于 TTL 的惰性生命周期管理 [src/agentscope/app/workspace_manager/_local_workspace_manager.py:15-22]()。

### DockerWorkspaceManager
在专用 Docker 容器内编排 `DockerWorkspace` 实例 [src/agentscope/app/workspace_manager/_docker_workspace_manager.py:2-8]()。它支持 `PER_AGENT` 或 `PER_SESSION` 隔离，将工作目录绑定挂载到 `/workspace`，并使用确定性容器命名（`as_ws_<workspace_id>`）以支持跨进程重启的重新附加 [src/agentscope/app/workspace_manager/_docker_workspace_manager.py:15-18]()。它还通过 `WorkspacePrewarmMixin` 支持预热 [src/agentscope/app/workspace_manager/_docker_workspace_manager.py:49-52]()。

### E2BWorkspaceManager
使用 `AsyncSandbox` 与 E2B 云沙箱平台集成 [src/agentscope/app/workspace_manager/_e2b_workspace_manager.py:2-21]()。它使用沙箱元数据（`agentscope.workspace.id`）进行重新附加，并支持预热缓冲区 [src/agentscope/app/workspace_manager/_e2b_workspace_manager.py:16-21]()。

### K8sWorkspaceManager
编排 Kubernetes Pod 和 PersistentVolumeClaim（PVC），通过挂载已供应的卷确保 Pod 重启后的数据持久性 [src/agentscope/app/workspace_manager/_k8s_workspace_manager.py:2-16]()。

### DaytonaWorkspaceManager
通过 Daytona 管理开发环境 [src/agentscope/app/workspace_manager/_daytona_workspace_manager.py:2-15]()。它在创建时将 `workspace_id` 写入沙箱标签 `agentscope.workspace.id` 以便重新附加，并为每个工作区实例化专用的提供方客户端 [src/agentscope/app/workspace_manager/_daytona_workspace_manager.py:10-18]()。

### OpenSandboxWorkspaceManager
编排 OpenSandbox 环境，通过沙箱元数据查找（`agentscope.workspace.id`）重新附加，并管理暂停和恢复等生命周期转换 [src/agentscope/app/workspace_manager/_opensandbox_workspace_manager.py:2-28]()。

### BubblewrapWorkspaceManager
管理基于 Linux Bubblewrap 的沙箱（`BubblewrapWorkspace`）[src/agentscope/app/workspace_manager/_bubblewrap_workspace_manager.py:2-38]()。它使用 `basedir`、`user_id` 和 `workspace_id` 结合 `blake2b` 哈希来解析主机工作目录，以实现文件系统隔离 [src/agentscope/app/workspace_manager/_bubblewrap_workspace_manager.py:24-38]()。

### AppleContainerWorkspaceManager
适用于 Apple Silicon 上 macOS 的 `AppleContainerWorkspace` 生命周期管理器 [src/agentscope/app/workspace_manager/_applecontainer_workspace_manager.py:2-17]()。它直接拉取 OCI 镜像，使用确定性容器名称进行重新附加，并通过 `close_all()` 执行并行拆除 [src/agentscope/app/workspace_manager/_applecontainer_workspace_manager.py:11-17]()。

来源：[src/agentscope/app/workspace_manager/__init__.py:1-30]()，[src/agentscope/app/workspace_manager/_docker_workspace_manager.py:2-52]()，[src/agentscope/app/workspace_manager/_daytona_workspace_manager.py:2-23]()，[src/agentscope/app/workspace_manager/_applecontainer_workspace_manager.py:2-48]()

---

## TTL 与空闲清扫

工作区管理器实现生存时间（TTL）缓存，以优化性能并防止资源耗尽。

*   **TTL 配置**：每个管理器接受 `ttl` 参数（默认 `3600.0` 秒）和 `sweep_interval` [src/agentscope/app/workspace_manager/_applecontainer_workspace_manager.py:50-64]()。
*   **后台清扫任务**：当通过异步上下文管理器（`__aenter__`）进入时，管理器会生成后台 `_sweep_task` [src/agentscope/app/workspace_manager/_applecontainer_workspace_manager.py:45-48]()。
*   **逐出逻辑**：清扫器定期遍历缓存条目，评估 `time.monotonic() - last_access > ttl`，并对过期实例调用工作区关闭（`close()`）[src/agentscope/app/workspace_manager/_daytona_workspace_manager.py:175-187]()。

来源：[src/agentscope/app/workspace_manager/_applecontainer_workspace_manager.py:50-114]()，[src/agentscope/app/workspace_manager/_daytona_workspace_manager.py:175-187]()

---

## 应用层集成与数据流

工作区管理器在应用启动期间（在 FastAPI 生命周期处理器中）注册，并在智能体执行期间由聊天服务查询。

### 工作区解析时序

**工作区解析时序**
```mermaid
sequenceDiagram
    participant ChatService as "ChatService"
    participant StorageBase as "StorageBase"
    participant WorkspaceManagerBase as "WorkspaceManagerBase"
    participant WorkspaceBase as "WorkspaceBase"

    ChatService->>StorageBase: "get_session(user_id, agent_id, session_id)"
    StorageBase-->>ChatService: "SessionRecord"
    ChatService->>WorkspaceManagerBase: "get_workspace(user_id, agent_id, session_id, workspace_id)"
    alt "Cache Hit"
        WorkspaceManagerBase->>WorkspaceManagerBase: "_cache[workspace_id]"
    else "Cache Miss"
        WorkspaceManagerBase->>WorkspaceBase: "initialize()"
        WorkspaceManagerBase->>WorkspaceManagerBase: "_cache[workspace_id] = (ws, time)"
    end
    WorkspaceManagerBase-->>ChatService: "WorkspaceBase instance"
    ChatService->>WorkspaceBase: "list_mcps() / list_tools()"
```
来源：[src/agentscope/app/workspace_manager/_applecontainer_workspace_manager.py:149-185]()，[src/agentscope/app/workspace_manager/_base.py:83-171]()

### 系统组件关联

**工作区管理实体映射**
```mermaid
graph TD
    AppLayer["FastAPI.state"] -->|contains| WMB["WorkspaceManagerBase"]
    
    subgraph Managers
        WMB -->|specializes| ACM["AppleContainerWorkspaceManager"]
        WMB -->|specializes| DWM["DaytonaWorkspaceManager"]
        WMB -->|specializes| BWM["BubblewrapWorkspaceManager"]
        WMB -->|specializes| LWM["LocalWorkspaceManager"]
        WMB -->|specializes| DKM["DockerWorkspaceManager"]
        WMB -->|specializes| K8SM["K8sWorkspaceManager"]
        WMB -->|specializes| OSWM["OpenSandboxWorkspaceManager"]
        WMB -->|specializes| E2BWM["E2BWorkspaceManager"]
    end
    
    subgraph Workspaces
        ACM -->|produces| ACW["AppleContainerWorkspace"]
        DWM -->|produces| DW["DaytonaWorkspace"]
        BWM -->|produces| BW["BubblewrapWorkspace"]
        LWM -->|produces| LW["LocalWorkspace"]
        DKM -->|produces| DKW["DockerWorkspace"]
        K8SM -->|produces| K8SW["K8sWorkspace"]
        OSWM -->|produces| OSW["OpenSandboxWorkspace"]
        E2BWM -->|produces| E2BW["E2BWorkspace"]
    end
    
    WMB -->|assigns_id_via| IP["IsolationPolicy"]
    ACW -->|implements| WB["WorkspaceBase"]
    DW -->|implements| WB
    BW -->|implements| WB
    LW -->|implements| WB
    DKW -->|implements| WB
    K8SW -->|implements| WB
    OSW -->|implements| WB
    E2BW -->|implements| WB
```
来源：[src/agentscope/app/workspace_manager/_base.py:28-40]()，[src/agentscope/app/workspace_manager/_applecontainer_workspace_manager.py:37-48]()，[src/agentscope/app/workspace_manager/__init__.py:1-30]()

---
