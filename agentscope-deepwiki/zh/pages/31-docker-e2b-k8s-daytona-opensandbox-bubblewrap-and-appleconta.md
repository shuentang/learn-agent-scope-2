# Docker、E2B、K8s、Daytona、OpenSandbox、Bubblewrap 和 AppleContainer 工作区

AgentScope 通过沙箱化 `Workspace` 后端提供隔离且可复现的执行环境 [src/agentscope/workspace/_sandboxed_base.py:15-17]()。本地工作区直接在主机的文件系统上运行，而沙箱化后端则通过统一的网关架构管理隔离的执行上下文 [src/agentscope/workspace/_mcp_gateway/_mcp_gateway_app.py:2-30]()。

来源：[src/agentscope/workspace/_sandboxed_base.py:15-17]()，[src/agentscope/workspace/_mcp_gateway/_mcp_gateway_app.py:2-30]()

---

## 沙箱化工作区架构

所有沙箱化工作区后端——包括 Docker、E2B、Kubernetes、Daytona、OpenSandbox、Bubblewrap 和 AppleContainer——都继承自 `SandboxedWorkspaceBase` [src/agentscope/workspace/_sandboxed_base.py:15-17]()。该基类为运行沙箱内 **MCP 网关**进程的环境定义了模板方法生命周期 [src/agentscope/workspace/_mcp_gateway/_mcp_gateway_app.py:2-30]()。

来源：[src/agentscope/workspace/_sandboxed_base.py:15-17]()，[src/agentscope/workspace/_mcp_gateway/_mcp_gateway_app.py:2-30]()

---

## 网关 Shim 与传输

为了避免复杂的主机到沙箱网络可达性或端口转发需求，AgentScope 使用 **Gateway Shim** 机制 [src/agentscope/workspace/_utils.py:124-137]()：

1. **请求执行**：主机侧的 `GatewayClient` 通过使用 `backend.exec_shell` 在沙箱内生成轻量级 Python 脚本来触发请求 [src/agentscope/workspace/_e2b/_e2b_workspace.py:28-30]()。
2. **Shim 操作**：该脚本对沙箱内运行的网关进程执行本地回环 HTTP 调用 [src/agentscope/workspace/_mcp_gateway/_mcp_gateway_app.py:2-30]()。
3. **数据中继**：小响应通过 `stdout` 直接返回。大型负载溢出到临时文件以保护主机内存 [src/agentscope/workspace/_utils.py:124-137]()。
4. **安全**：通信通过工作区初始化期间生成的 bearer token 进行保护。

标题：网关通信流程与代码实体映射
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        HostProcess["HostProcessLayer"] -->|DispatchesCommand| SandboxEnv["SandboxExecutionEnvironment"]
    end

    subgraph "CodeEntitySpace"
        GatewayClient["GatewayClient"] -->|CallsExecShell| BackendBase["SandboxedWorkspaceBase"]
        BackendBase -->|ExecutesShimScript| SandboxTmpDir["SANDBOX_WORKDIR"]
        SandboxTmpDir -->|HTTPPostGet| FastAPIGateway["_mcp_gateway_app.py"]
        FastAPIGateway -->|RouteHandlers| RouteMcps["_add_mcp / _list_mcps"]
        RouteMcps -->|ManagesState| StateClass["_State"]
    end
```
来源：[src/agentscope/workspace/_e2b/_e2b_workspace.py:28-30]()，[src/agentscope/workspace/_utils.py:124-137]()，[src/agentscope/workspace/_mcp_gateway/_mcp_gateway_app.py:2-30]()

---

## DockerWorkspace

`DockerWorkspace` 使用 `aiodocker` 实现容器化执行环境 [src/agentscope/workspace/_docker/_docker_workspace.py:43-148]()。

* **基于内容哈希的构建**：镜像通过 `prepare_build_context` 构建 [src/agentscope/workspace/_docker/_make_dockerfile.py:31-37]()。Dockerfile 模板和依赖项的 SHA-256 哈希用作镜像标签；已存在的标签会跳过构建。
* **持久化**：指定 `host_workdir` 时，它会绑定挂载到容器内的 `/workspace` [src/agentscope/workspace/_docker/_docker_workspace.py:116-118]()，确保 `.mcp`、`skills/` 和 `sessions/` 在容器重启后仍然存在。
* **GatewayClient**：管理容器内的 FastAPI 进程，直接读取 `.mcp` 配置 [src/agentscope/workspace/_docker/_docker_workspace.py:14-17]()。

标题：Docker 工作区实体映射
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        ContainerLifeCycle["ContainerLifeCycleManagement"] -->|BuildsAndRuns| ContainerContainer["IsolatedDockerContainer"]
    end

    subgraph "CodeEntitySpace"
        DockerWorkspace["DockerWorkspace"] -->|Inherits| SandboxedWorkspaceBase["SandboxedWorkspaceBase"]
        DockerWorkspace -->|Drives| DockerBackend["DockerBackend"]
        DockerWorkspace -->|Uses| GatewayClient["GatewayClient"]
        DockerBackend -->|ExecutesContainerShell| ContainerApp["_mcp_gateway_app.py"]
        ContainerApp -->|RestoresMCPClients| MCPClient["MCPClient"]
    end
```
来源：[src/agentscope/workspace/_docker/_docker_workspace.py:43-148]()，[src/agentscope/workspace/_docker/_make_dockerfile.py:31-37]()，[src/agentscope/workspace/_sandboxed_base.py:15-17]()

---

## E2BWorkspace

`E2BWorkspace` 使用 E2B SDK（`e2b.AsyncSandbox`）提供基于云的沙箱 [src/agentscope/workspace/_e2b/_e2b_workspace.py:66-153]()。

* **重新附加**：`initialize()` 通过 E2B 元数据中的 `METADATA_WORKSPACE_ID_KEY` 搜索现有沙箱以恢复它们 [src/agentscope/workspace/_e2b/_e2b_workspace.py:52-59]()。
* **引导序列**：安装 `uv`、创建网关 venv、使用 `--no-deps` 安装 `agentscope`，并在缺失时上传网关脚本 [src/agentscope/workspace/_e2b/_e2b_workspace.py:20-25]()。
* **持久化**：`close()` 调用 `sandbox.pause()`，为后续会话保留整个云文件系统 [src/agentscope/workspace/_e2b/_e2b_workspace.py:10-16]()。

标题：E2B 沙箱交互流程
```mermaid
sequenceDiagram
    participant W as "E2BWorkspace"
    participant S as "e2b.AsyncSandbox"
    participant B as "E2BBackend"

    W->>S: "list(query=metadata.workspace_id)"
    alt "Not Found"
        W->>S: "create(template)"
        W->>S: "run(bootstrap_commands)"
    else "Found"
        W->>S: "connect(sandbox_id)"
    end
    W->>B: "bind(sandbox_handle)"
    W->>S: "exec_shell(python3 gateway.py)"
```
来源：[src/agentscope/workspace/_e2b/_e2b_workspace.py:10-59]()，[src/agentscope/workspace/_e2b/_e2b_backend.py:1-50]()

---

## K8s 与 OpenSandbox 工作区

### K8sWorkspace
使用 `kubernetes_asyncio` 以 Kubernetes Pod 作为工作区后端。
* **持久化**：使用名为 `as-ws-{workspace_id}` 的 PersistentVolumeClaim（PVC），挂载到 `/workspace`，以在 Pod 重启后保留状态。
* **生命周期**：`initialize()` 按标签复用现有 Pod 或供应新 Pod；`close()` 删除 Pod，但默认保留 PVC。

### OpenSandboxWorkspace
与 OpenSandbox 远程沙箱服务集成 [tests/backend_opensandbox_test.py:42-65]()。使用 `OpenSandboxBackend` 封装远程执行和文件 API。
* **元数据重新附加**：依赖 `METADATA_WORKSPACE_ID_KEY` 来发现并附加到现有远程沙箱。
* **引导**：支持在初始供应期间将 `apt-get` 和 `uv` 设置以流式方式注入精简基础镜像。

来源：[tests/backend_opensandbox_test.py:42-65]()，[src/agentscope/workspace/_opensandbox/_opensandbox_backend.py:2-47]()

---

## DaytonaWorkspace

`DaytonaWorkspace` 利用 Daytona SDK 进行远程工作区管理 [tests/workspace_daytona_test.py:59-65]()。

* **基于标签的重新附加**：使用 `METADATA_WORKSPACE_ID_KEY` 通过标签附加到现有 Daytona 工作区 [tests/workspace_daytona_test.py:59-65]()。
* **工作目录检测**：在路由网关操作之前，自动发现 Daytona 环境内的项目根目录 [tests/workspace_daytona_test.py:142-156]()。
* **空闲管理**：通过优雅关闭请求兼容 Daytona 的空闲清理例程 [tests/workspace_daytona_test.py:189-197]()。

来源：[tests/workspace_daytona_test.py:59-197]()

---

## BubblewrapWorkspace

`BubblewrapWorkspace` 使用 `bwrap` 提供本地 Linux 沙箱 [tests/workspace_bubblewrap_test.py:99-123]()。

* **文件系统隔离**：将标准系统目录挂载为只读，同时为 `/tmp` 和 `/run` 提供临时的 `tmpfs` 层 [tests/workspace_bubblewrap_test.py:3-31]()。
* **持久化**：支持 `host_workdir`（绑定挂载到 `/workspace`）和用于缓存 `uv` 与 `pip` 包的 `host_cache_dir` [tests/workspace_bubblewrap_test.py:164-174]()。
* **网络共享**：需要 `share_net=True` 才能允许通过回环与 MCP 网关进行 TCP 通信 [tests/workspace_bubblewrap_test.py:137-141]()。

来源：[tests/workspace_bubblewrap_test.py:3-174]()，[src/agentscope/workspace/_utils.py:18-79]()

---

## AppleContainerWorkspace

`AppleContainerWorkspace` 使用 `container` CLI 在 macOS（v26+ Apple Silicon）上提供沙箱化执行 [src/agentscope/workspace/_applecontainer/_applecontainer_workspace.py:75-102]()。

* **AppleContainerBackend**：驱动 `container` CLI 进行容器执行、复制和进程管理 [src/agentscope/workspace/_applecontainer/_applecontainer_workspace.py:152-166]()。
* **OCI 镜像支持**：拉取并缓存符合 OCI 的基础镜像 [src/agentscope/workspace/_applecontainer/_applecontainer_workspace.py:167-172]()。
* **生命周期**：`initialize()` 设置容器，通过 `uv` 引导网关环境，并启动 MCP 网关 [src/agentscope/workspace/_applecontainer/_applecontainer_workspace.py:157-166]()。

来源：[src/agentscope/workspace/_applecontainer/_applecontainer_workspace.py:75-166]()，[tests/workspace_applecontainer_test.py:4-25]()

---

## 共享 MCP 网关模块

所有沙箱化后端共享 `_mcp_gateway` 模块，以实现集中的工具执行 [src/agentscope/workspace/_mcp_gateway/_mcp_gateway_app.py:2-30]()。

* **GatewayClient**：主机侧外观，处理请求认证和命令中继 [src/agentscope/workspace/_gateway_client.py:2-8]()。
* **GatewayMCPClient**：`MCPClient` 实现，其连接生命周期方法映射到网关 HTTP 调用 [src/agentscope/workspace/_gateway_client.py:173-186]()。
* **GatewayMCPTool**：`ToolBase` 实现，其执行通过网关 shim 调用远程工具 [src/agentscope/workspace/_gateway_client.py:57-155]()。

来源：[src/agentscope/workspace/_mcp_gateway/_mcp_gateway_app.py:2-30]()，[src/agentscope/workspace/_gateway_client.py:2-189]()

---

## 后端实现矩阵

| 实现 | 主要技术 | 持久化层 | 操作系统支持 |
| :--- | :--- | :--- | :--- |
| `LocalWorkspace` | `asyncio.subprocess` | 主机文件系统 | 跨平台 |
| `DockerWorkspace` | `aiodocker` | 主机绑定挂载 | 跨平台 |
| `E2BWorkspace` | `e2b.AsyncSandbox` | 云磁盘（暂停的沙箱） | 云 |
| `K8sWorkspace` | `kubernetes_asyncio` | PersistentVolumeClaim（PVC） | K8s 集群 |
| `DaytonaWorkspace`| `daytona` SDK | Daytona 工作区存储 | 云/自托管 |
| `BubblewrapWorkspace`| `bwrap` CLI | 主机绑定挂载 | 仅 Linux |
| `AppleContainerWorkspace`| `container` CLI | 容器文件系统 | macOS（Apple Silicon） |

来源：[src/agentscope/workspace/_gateway_client.py:2-189]()，[src/agentscope/workspace/_utils.py:18-79]()，[src/agentscope/workspace/_e2b/_e2b_workspace.py:7-35]()，[src/agentscope/workspace/_applecontainer/_applecontainer_workspace.py:1-37]()

---
