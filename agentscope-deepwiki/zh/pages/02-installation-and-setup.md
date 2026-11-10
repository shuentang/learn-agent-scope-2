# 安装与设置

本页引导用户完成 AgentScope 2.0 的设置，详细说明 Python 要求、通过 `pip` 或 `uv` 的安装选项、`pyproject.toml` 中定义的可选依赖组、用于持久化存储和消息总线路由的 Redis 配置，以及启动基于 FastAPI 的智能体服务示例。

来源：[pyproject.toml:1-216]()

---

## 先决条件

AgentScope 2.0 根据所使用的功能，需要特定的运行时环境、包管理器和外部服务。

- **Python 版本**：严格要求 Python `>=3.11`，以支持高级类型标注、现代语法特性和异步原语 [pyproject.toml:20]()。
- **包管理器**：`pip` 或 `uv`（推荐用于高性能依赖解析）。
- **Redis**：通过 `RedisStorage` 进行有状态存储以及通过 `RedisMessageBus` 进行消息传递时需要 [pyproject.toml:74]()、[examples/agent_service/README.md:28-41]()。
- **ripgrep（`rg`）**：如果要在 `LocalWorkspace` 内执行内置 `Grep` 工具，则需要它 [pyproject.toml:111-112]()。
- **沙箱后端**：如果使用容器化或隔离工作区后端选项，则需要 `Docker`、`Kubernetes` 或专用沙箱库 [pyproject.toml:92-102]()。

来源：[pyproject.toml:20]()、[pyproject.toml:74]()、[pyproject.toml:92-102]()、[pyproject.toml:111-112]()、[examples/agent_service/README.md:28-41]()

---

## 安装方法

### 通过包管理器安装

要安装核心框架（包括基础 LLM 客户端和消息协议），请运行：

```bash
# Using uv (recommended)
uv pip install agentscope

# Using pip
pip install agentscope
```

来源：[pyproject.toml:1-216]()

### 从源码安装（可编辑模式）

面向框架贡献者或跟踪仓库源代码的用户：

```bash
# Pull the source code from GitHub
git clone https://github.com/agentscope-ai/agentscope.git
cd agentscope

# Install the package in editable mode
uv pip install -e .
```

如需进行开发并运行测试套件（`pytest`、`aiosqlite`、`moto`），请安装 `dev` 额外依赖组 [pyproject.toml:197-216]()：

```bash
uv pip install -e ".[dev]"
```

来源：[pyproject.toml:197-216]()、[README.md:112-120]()

---

## 可选依赖组

AgentScope 在 `pyproject.toml` 内将专门能力组织为模块化的可选依赖组 [pyproject.toml:54-195]()。这可避免核心安装因沉重的领域专用库而膨胀。

### 自然语言空间到代码实体空间：可选依赖

下图将自然语言形式的安装额外项映射到相应的 Python 包依赖和代码模块。

```mermaid
graph TD
    subgraph "Natural_Language_Space"
        E_MODELS["Model Extensions"]
        E_SERVICE["Service & API Layer"]
        E_STORAGE["Storage & Redis Bus"]
        E_WORKSPACE["Sandboxed Workspaces"]
        E_RAG["RAG & Document Parsers"]
        E_VDB["Vector Databases"]
        E_MEMORY["Long-term Memory"]
        E_REALTIME["Realtime Voice"]
        E_TUI["Terminal UI"]
        E_A2A["A2A Protocol"]
    end

    subgraph "Code_Entity_Space"
        PY_MOD["pyproject.toml [pyproject.toml:54-195]"]
        M_PKG["google-genai, ollama, xai-sdk, typesafe-sdk [pyproject.toml:55-59]"]
        S_PKG["fastapi, uvicorn, apscheduler, ag-ui-protocol [pyproject.toml:67-73]"]
        ST_PKG["redis, sqlalchemy, alembic, aioboto3 [pyproject.toml:75-84]"]
        WS_PKG["aiodocker, e2b, daytona, kubernetes-asyncio, opensandbox [pyproject.toml:92-102]"]
        RAG_PKG["pypdf, python-pptx, python-docx, openpyxl, xlrd, pandas [pyproject.toml:137-144]"]
        VDB_PKG["qdrant-client, pymilvus, milvus-lite, pymongo, elasticsearch [pyproject.toml:128-134]"]
        MEM_PKG["mem0ai, reme-ai [pyproject.toml:153-155]"]
        RT_PKG["websockets, sounddevice [pyproject.toml:115-118]"]
        TUI_PKG["textual [pyproject.toml:120-122]"]
        A2A_PKG["a2a-sdk [pyproject.toml:124-126]"]
    end

    E_MODELS --> PY_MOD
    E_SERVICE --> PY_MOD
    E_STORAGE --> PY_MOD
    E_WORKSPACE --> PY_MOD
    E_RAG --> PY_MOD
    E_VDB --> PY_MOD
    E_MEMORY --> PY_MOD
    E_REALTIME --> PY_MOD
    E_TUI --> PY_MOD
    E_A2A --> PY_MOD

    PY_MOD --> M_PKG
    PY_MOD --> S_PKG
    PY_MOD --> ST_PKG
    PY_MOD --> WS_PKG
    PY_MOD --> RAG_PKG
    PY_MOD --> VDB_PKG
    PY_MOD --> MEM_PKG
    PY_MOD --> RT_PKG
    PY_MOD --> TUI_PKG
    PY_MOD --> A2A_PKG
```

来源：[pyproject.toml:54-195]()、[pyproject.toml:55-59]()、[pyproject.toml:67-73]()、[pyproject.toml:75-84]()、[pyproject.toml:92-102]()、[pyproject.toml:115-118]()、[pyproject.toml:120-122]()、[pyproject.toml:124-126]()、[pyproject.toml:128-134]()、[pyproject.toml:137-144]()、[pyproject.toml:153-155]()

### 依赖组参考表

| 额外依赖组 | 安装命令 | 目标能力 |
| :--- | :--- | :--- |
| `model-gemini` | `pip install "agentscope[model-gemini]"` | Gemini（`google-genai`）集成 [pyproject.toml:56]() |
| `model-ollama` | `pip install "agentscope[model-ollama]"` | Ollama（`ollama`）集成 [pyproject.toml:57]() |
| `model-xai` | `pip install "agentscope[model-xai]"` | xAI（`xai-sdk`）集成 [pyproject.toml:58]() |
| `classifier-jev` | `pip install "agentscope[classifier-jev]"` | Jev 分类器（`typesafe-sdk`）集成 [pyproject.toml:59]() |
| `models` | `pip install "agentscope[models]"` | 所有模型集成（Gemini、Ollama、xAI）[pyproject.toml:60-64]() |
| `classifiers` | `pip install "agentscope[classifiers]"` | 所有分类器集成（Jev）[pyproject.toml:65]() |
| `service` | `pip install "agentscope[service]"` | FastAPI 应用托管、Uvicorn、APScheduler 以及 `ag-ui-protocol` [pyproject.toml:67-73]() |
| `storage-redis` | `pip install "agentscope[storage-redis]"` | 用于 `RedisStorage` 和 `RedisMessageBus` 的 Redis 客户端 [pyproject.toml:75]() |
| `storage-sql` | `pip install "agentscope[storage-sql]"` | SQLAlchemy 2.0 异步和 Alembic 数据库迁移 [pyproject.toml:79-82]() |
| `storage-s3` | `pip install "agentscope[storage-s3]"` | 兼容 S3 的 blob 存储（`aioboto3`）[pyproject.toml:84]() |
| `channel` | `pip install "agentscope[channel]"` | Lark、Discord 和 DingTalk 通道集成 [pyproject.toml:86-90]() |
| `workspace-docker` | `pip install "agentscope[workspace-docker]"` | Docker 工作区后端（`aiodocker`）[pyproject.toml:92]() |
| `workspace-e2b` | `pip install "agentscope[workspace-e2b]"` | E2B 工作区后端（`e2b`）[pyproject.toml:93]() |
| `workspace-daytona` | `pip install "agentscope[workspace-daytona]"` | Daytona 工作区后端（`daytona`）[pyproject.toml:94]() |
| `workspace-k8s` | `pip install "agentscope[workspace-k8s]"` | Kubernetes 工作区后端（`kubernetes-asyncio`）[pyproject.toml:95]() |
| `workspace-opensandbox` | `pip install "agentscope[workspace-opensandbox]"` | OpenSandbox 工作区后端（`opensandbox`）[pyproject.toml:96]() |
| `workspace` | `pip install "agentscope[workspace]"` | 所有工作区后端 [pyproject.toml:97-103]() |
| `tools` | `pip install "agentscope[tools]"` | 用于内置 `Grep` 工具的 `ripgrep` 二进制文件 [pyproject.toml:111-113]() |
| `realtime` | `pip install "agentscope[realtime]"` | 用于实时语音功能的 `websockets` 和 `sounddevice` [pyproject.toml:115-118]() |
| `tui` | `pip install "agentscope[tui]"` | 用于终端 UI 的 `textual` [pyproject.toml:120-122]() |
| `a2a` | `pip install "agentscope[a2a]"` | 用于支持 A2A 协议的 `a2a-sdk` [pyproject.toml:124-126]() |
| `vdb-qdrant` | `pip install "agentscope[vdb-qdrant]"` | Qdrant 向量存储后端（`qdrant-client`）[pyproject.toml:128]() |
| `vdb-milvus` | `pip install "agentscope[vdb-milvus]"` | Milvus Lite 和 PyMilvus 向量存储后端 [pyproject.toml:129-132]() |
| `vdb-mongodb`| `pip install "agentscope[vdb-mongodb]"`| MongoDB 向量搜索后端（`pymongo`）[pyproject.toml:133]() |
| `vdb-elasticsearch` | `pip install "agentscope[vdb-elasticsearch]"` | Elasticsearch 稠密向量存储后端（`elasticsearch`）[pyproject.toml:134]() |
| `rag` | `pip install "agentscope[rag]"` | 文档解析器（`pypdf`、`python-pptx`、`python-docx`、`openpyxl`、`xlrd`、`pandas`）[pyproject.toml:137-144]() |
| `memory-mem0` | `pip install "agentscope[memory-mem0]"` | Mem0 长期记忆中间件（`mem0ai`）[pyproject.toml:153]() |
| `memory-reme` | `pip install "agentscope[memory-reme]"` | ReMe 长期记忆中间件（`reme-ai`）[pyproject.toml:155]() |
| `memory` | `pip install "agentscope[memory]"` | 所有长期记忆中间件（Mem0、ReMe）[pyproject.toml:156-159]() |
| `full` | `pip install "agentscope[full]"` | 包含所有可选额外项的完整安装 [pyproject.toml:176-195]() |

来源：[pyproject.toml:54-195]()

---

## Redis 设置

多租户智能体服务依赖 Redis，通过 `RedisStorage` 维护分布式会话状态，并通过 `RedisMessageBus` 协调智能体消息传递 [pyproject.toml:75]()、[examples/agent_service/README.md:28-41]()。

### 平台部署命令

| 操作系统 / 工具 | 命令 |
| :--- | :--- |
| **macOS（Homebrew）** | `brew install redis && brew services start redis` [examples/agent_service/README.md:31-33]() |
| **Linux（APT / Systemd）** | `sudo apt install redis-server && sudo systemctl start redis-server` [examples/agent_service/README.md:35-37]() |
| **Docker 容器** | `docker run --rm -p 6379:6379 redis:7` [examples/agent_service/README.md:39-41]() |

来源：[pyproject.toml:75]()、[examples/agent_service/README.md:28-41]()

---

## 运行示例智能体服务

`examples/agent_service` 目录提供了一个 FastAPI 应用，演示多租户会话管理、调度和工作区执行 [examples/agent_service/README.md:1-11]()。

### 自然语言空间到代码实体空间：智能体服务执行

下图将自然语言中的面向用户操作连接到后端路由函数、应用工厂和执行服务。

```mermaid
graph TD
    subgraph "Natural_Language_User_Space"
        NL_START["Start Agent Service Backend"]
        NL_UI["Launch React Web UI"]
        NL_REQ["Send Chat Message Request"]
    end

    subgraph "Code_Entity_Space"
        CE_MAIN["examples/agent_service/main.py"]
        CE_APP["agentscope.app.create_app()"]
        CE_ROUTER["FastAPI Router Endpoints"]
        CE_STORAGE["agentscope.app.storage.RedisStorage"]
        CE_CHAT_SERVICE["agentscope.app._service.ChatService"]
        CE_AGENT["agentscope.agent.Agent.reply_stream()"]
    end

    NL_START --> CE_MAIN
    CE_MAIN --> CE_APP
    CE_APP --> CE_ROUTER
    NL_UI --> CE_ROUTER
    NL_REQ --> CE_ROUTER
    CE_ROUTER --> CE_STORAGE
    CE_ROUTER --> CE_CHAT_SERVICE
    CE_CHAT_SERVICE --> CE_AGENT
```

来源：[examples/agent_service/README.md:1-63]()

### 执行步骤

1. **启动后端服务**：
   导航到服务目录并运行主入口点：
   ```bash
   cd examples/agent_service
   python main.py
   ```
   [examples/agent_service/README.md:43-49]()

2. **启动配套 Web UI**：
   在另一个终端中，安装依赖并启动 React 开发服务器：
   ```bash
   cd examples/web_ui/
   pnpm install
   pnpm dev
   ```
   [examples/agent_service/README.md:51-61]()

3. 将 Web UI 端点配置为指向 `http://localhost:8000`，以便与多租户智能体系统交互 [examples/agent_service/README.md:63-63]()。

来源：[examples/agent_service/README.md:1-63]()

---
