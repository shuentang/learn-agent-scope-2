# AgentScope 2.0 中文字档（DeepWiki 全量翻译）

> 来源：https://deepwiki.com/modelscope/agentscope
> 抓取与翻译时间：2026-11-10 ｜ 共 68 页 ｜ 英文原文见 `agentscope-deepwiki-en.md`
> 阅读建议：先看 `学习路线与总结.md`，再按路线回查对应章节。

## 目录

- 1 概述
  - 1.1 安装与设置
  - 1.2 核心概念与架构
- 2 智能体系统
  - 2.1 智能体类与 ReAct 循环
  - 2.2 智能体配置
  - 2.3 智能体状态与上下文
  - 2.4 消息协议与内容块
  - 2.5 中间件系统
  - 2.6 权限系统
  - 2.7 流水线、SOP 引擎与 A2A 智能体
- 3 模型集成
  - 3.1 ChatModelBase 与提供方架构
  - 3.2 DashScope 集成
  - 3.3 OpenAI 与兼容 API
  - 3.4 Gemini 与 Anthropic 集成
  - 3.5 消息格式化器
  - 3.6 流式、结构化输出与工具调用
  - 3.7 嵌入模型
  - 3.8 文本转语音（TTS）模型
  - 3.9 分类器模型
  - 3.10 模型路由
  - 3.11 语音识别（ASR）模型
- 4 工具系统
  - 4.1 工具包核心架构
  - 4.2 工具注册与适配器
  - 4.3 内置工具与技能
  - 4.4 MCP 集成
- 5 工作区系统
  - 5.1 WorkspaceBase 与 LocalWorkspace
  - 5.2 Docker、E2B、K8s、Daytona、OpenSandbox、Bubblewrap 和 AppleContainer 工作区
  - 5.3 工作区管理器
- 6 智能体服务（应用层）
  - 6.1 应用工厂与路由
  - 6.2 存储层与消息总线
  - 6.3 会话管理与聊天执行
  - 6.4 调度器与定时任务
  - 6.5 智能体团队
  - 6.6 Hub 系统
  - 6.7 通道系统
  - 6.8 资源访问策略
- 7 可观测性
  - 7.1 OpenTelemetry 集成
  - 7.2 追踪中间件与装饰器
- 8 Web 界面（Web UI）
  - 8.1 前端架构与 API 客户端
  - 8.2 聊天组件与工具渲染器
  - 8.3 智能体与凭据管理 UI
  - 8.4 面板系统与工作区 UI
- 9 高级主题
  - 9.1 多模态内容处理
  - 9.2 人机协同（HITL）与外部执行
  - 9.3 扩展 AgentScope
  - 9.4 CI/CD 与开发工作流
  - 9.5 长期记忆
    - 9.5.1 Mem0 中间件
    - 9.5.2 ReMeMiddleware
    - 9.5.3 AgenticMemoryMiddleware
  - 9.6 终端控制台与 TUI 界面
- 10 RAG 系统
  - 10.1 RAG 核心流水线
  - 10.2 向量存储后端
  - 10.3 RAG 服务层
  - 10.4 RAGMiddleware
- 11 实时语音智能体
  - 11.1 RealtimeModelBase 与各提供方实现
  - 11.2 实时事件、传输层与 RealtimeAgent
- 12 术语表

---

<!-- 1 -->
# 1 概述
本文介绍 AgentScope 2.0、其设计理念、核心能力以及高层系统架构 [README.md:64-70]()、[README_zh.md:64-70]()。本文是理解该框架各主要子系统如何集成、从而支持构建可用于生产的多智能体应用的入口。

有关安装选项、可选依赖组、Redis 环境设置以及运行示例智能体服务，请参阅[安装与设置](#1.1) [examples/agent_service/README.md:14-41]()。有关单一 `Agent` 类、消息块、工具包、工作区、中间件、权限引擎、事件流、消息总线以及 ReAct 循环等基础构建块的详细技术说明，请参阅[核心概念与架构](#1.2) [README.md:124-135]()。

来源：[README.md:64-70]()、[README_zh.md:64-70]()、[examples/agent_service/README.md:14-41]()、[README.md:124-135]()

---

## 什么是 AgentScope 2.0？

AgentScope 2.0 是一个可用于生产、易于使用的智能体框架，它提供必要的抽象，旨在跟上不断演进的 LLM 能力 [README.md:64-66]()、[README_zh.md:64-66]()。该框架要求 **Python 3.11** 或更高版本 [README.md:102-102]()、[README_zh.md:102-102]()，并在版本 `2.0.12dev` 下运行 [src/agentscope/_version.py:4-4]()。

AgentScope 2.0 不采用僵化的提示词和带有主观倾向的编排来约束模型，而是利用模型原生的推理与工具使用能力来构建灵活的多智能体工作流 [README.md:68-70]()、[README_zh.md:68-70]()。它全面支持多智能体团队、持久长期记忆、分布式检索增强生成（RAG）以及基于 FastAPI 的多租户智能体服务 [README.md:76-85]()、[README_zh.md:75-85]()。

来源：[README.md:64-102]()、[README_zh.md:64-102]()、[src/agentscope/_version.py:4-4]()

---

## 设计理念

AgentScope 2.0 的核心设计理念围绕若干架构支柱展开：

1.  **智能体化 LLM**：优先采用模型驱动的推理和动态工具调用，而非硬编码的控制流 [README.md:68-70]()、[README_zh.md:68-70]()。
2.  **单一核心智能体抽象**：将推理、工具管理和事件流统一到一致的 `Agent` 类中 [README.md:124-135]()。
3.  **延迟导入**：第三方库依赖严格在使用点导入，以保持轻量级核心运行时 [.github/copilot-instructions.md:10-18]()。
4.  **可观测执行**：异步事件流和追踪集成可深入观察智能体执行情况 [README.md:132-132]()。
5.  **生产部署**：通过 Redis 和异步 SQLAlchemy 存储后端，原生支持多租户状态持久化 [examples/agent_service/README.md:3-7]()。

有关详细的架构原则和核心类，请参阅[核心概念与架构](#1.2)。

来源：[README.md:68-70]()、[README_zh.md:68-70]()、[README.md:124-135]()、[.github/copilot-instructions.md:10-18]()、[examples/agent_service/README.md:3-7]()

---

## 高层架构

AgentScope 2.0 将其架构划分为不同的模块化层次，将应用入口与核心执行逻辑、模型工具以及基础设施后端清晰分离。

### 标题：系统架构图
```mermaid
graph TB
    subgraph "AppAndServiceLayer"
        WebUI["WebUI"]
        AgentService["AgentService"]
        FastAPI["FastAPIRouters"]
    end
    
    subgraph "AgentLayer"
        Agent["Agent"]
        ReActLoop["ReActLoop"]
        EventStream["AgentEventStream"]
        Middleware["MiddlewareBase"]
    end
    
    subgraph "ModelAndToolingLayer"
        ModelBase["ChatModelBase"]
        Toolkit["Toolkit"]
        MCP["MCPClient"]
        RAG["KnowledgeBase"]
        Memory["LongTermMemory"]
    end
    
    subgraph "InfrastructureLayer"
        Workspace["WorkspaceBase"]
        Storage["RedisStorage"]
        OTel["OpenTelemetryTracing"]
    end
    
    WebUI --> AgentService
    AgentService --> FastAPI
    FastAPI --> Agent
    
    Agent --> ReActLoop
    Agent --> ModelBase
    Agent --> Toolkit
    Agent --> Workspace
    Agent --> Middleware
    
    Middleware --> Memory
    ReActLoop --> EventStream
    Toolkit --> MCP
    AgentService --> Storage
    Agent --> OTel
```

来源：[README.md:76-85]()、[README_zh.md:75-85]()、[README.md:124-135]()

---

## 主要子系统

该框架组织为多个专门子系统，旨在无缝互操作。每个子系统都在专门的 wiki 页面中详细介绍。

| 子系统 | 关键代码实体 | 用途 | Wiki 章节 |
|---|---|---|---|
| **智能体系统** | `Agent`、`AgentEvent`、`MiddlewareBase` | 核心智能体架构、执行循环和中间件钩子 | [智能体系统](#2) |
| **模型集成** | `ChatModelBase`、`FormatterBase`、`CredentialBase` | 跨提供商的统一 LLM 抽象，并具备稳健的格式化能力 | [模型集成](#3) |
| **工具系统** | `Toolkit`、`ToolBase`、`MCPClient` | 工具编排、函数包装器以及模型上下文协议支持 | [工具系统](#4) |
| **工作区** | `WorkspaceBase`、`LocalWorkspace` | 沙箱化的本地和远程执行环境（Docker、K8s、E2B） | [工作区系统](#5) |
| **智能体服务** | `FastAPI`、`RedisStorage`、`MessageBus` | 多租户、多会话的生产服务层 | [智能体服务（应用层）](#6) |
| **RAG 系统** | `KnowledgeBase`、`VectorStoreBase`、`RAGMiddleware` | 具有多后端向量存储的检索增强生成流水线 | [RAG 系统](#10) |
| **记忆系统** | `Mem0Middleware`、`ReMeMiddleware`、`AgenticMemoryMiddleware` | 长期记忆集成后端 | [长期记忆](#9.5) |

来源：[README.md:124-136]()、[src/agentscope/middleware/__init__.py:5-10]()

---

## 消息协议与事件

AgentScope 2.0 通过其消息与事件协议，在自然语言智能体交互与强类型代码实体之间建立严格的对应关系。

### 标题：自然语言到代码的映射桥梁
```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        UserMsgNL["User Message"]
        AssistantReplyNL["Assistant Reply"]
        ThoughtNL["Internal Reasoning"]
        ToolCallNL["Action Tool Call"]
        MemoryNL["Long-Term Memory Hint"]
    end

    subgraph "CodeEntitySpace"
        MsgClass["Msg[src/agentscope/message/_msg.py]"]
        TextBlk["TextBlock[src/agentscope/message/_block.py]"]
        ThinkBlk["ThinkingBlock[src/agentscope/message/_block.py]"]
        ToolBlk["ToolCallBlock[src/agentscope/message/_block.py]"]
        HintBlk["HintBlock[src/agentscope/message/_block.py]"]
        EvtType["EventType[src/agentscope/event/_event.py]"]
    end

    UserMsgNL --> MsgClass
    AssistantReplyNL --> TextBlk
    ThoughtNL --> ThinkBlk
    ToolCallNL --> ToolBlk
    MemoryNL --> HintBlk
    MsgClass -.-> EvtType
```

来源：[README.md:124-135]()

---

## 社区与资源

*   **文档**：[https://docs.agentscope.io/](https://docs.agentscope.io/)
*   **GitHub 仓库**：[https://github.com/agentscope-ai/agentscope](https://github.com/agentscope-ai/agentscope)
*   **Discord 社区**：[https://discord.gg/eYMpfnkG8h](https://discord.gg/eYMpfnkG8h)
*   **许可证**：Apache 2.0 [README.md:46-51]()

来源：[README.md:11-51]()、[README.md:94-96]()

---

---

<!-- 1.1 -->
# 1.1 安装与设置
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

---

<!-- 1.2 -->
# 1.2 核心概念与架构
## 目的与范围
本页说明 AgentScope 2.0 的基本构建块，以及它们如何协同工作以创建可用于生产的智能体应用。你将了解核心架构抽象——统一的 `Agent` 类 `[src/agentscope/agent/_agent.py:117]`、基于块的消息传递（`Msg` 和 `ContentBlock`）`[src/agentscope/message/_base.py:71]`、`Toolkit`、`WorkspaceBase`、`MiddlewareBase`、`PermissionEngine`、`EventType` 流 `[src/agentscope/event/_event.py:25]`、`MessageBus`，以及它们如何组合。我们还会详细介绍 ReAct 推理-行动循环和流式事件模型。

来源：`[src/agentscope/agent/_agent.py:117-203]`、`[src/agentscope/message/_base.py:71-117]`、`[src/agentscope/event/_event.py:25-68]`

---

## 1. 核心抽象与组合

AgentScope 2.0 围绕若干主要类构建，这些类协同处理复杂的多租户推理、工具执行和状态管理。

### 统一的智能体类
AgentScope 的核心编排器是 `Agent` 类 `[src/agentscope/agent/_agent.py:117]`。智能体组合了聊天模型、工具包、权限、运行时配置和状态管理。

**智能体的关键组件**：
- **`model`**：用于生成推理和响应的 `ChatModelBase` 实例 `[src/agentscope/agent/_agent.py:143]`。
- **`toolkit`**：包含已注册工具、模型上下文协议（MCP）服务器和技能的 `Toolkit` 实例 `[src/agentscope/agent/_agent.py:201]`。
- **`state`**：跟踪对话历史、上下文和权限的 `AgentState` 实例 `[src/agentscope/agent/_agent.py:175]`。
- **`_engine`**：使用智能体权限上下文初始化的 `PermissionEngine`，用于管理工具执行安全性 `[src/agentscope/agent/_agent.py:193]`。
- **`middlewares`**：在关键生命周期钩子处拦截执行的中间件对象列表 `[src/agentscope/agent/_agent.py:148]`。
- **`offloader`**：可选卸载器，用于将压缩上下文或大型工具结果移至外部存储后端 `[src/agentscope/agent/_agent.py:196]`。
- **`model_config`**：聊天模型配置，包括回退模型和重试 `[src/agentscope/agent/_agent.py:176]`。
- **`context_config`**：上下文管理配置，包括压缩触发条件和保留比例 `[src/agentscope/agent/_agent.py:177]`。
- **`react_config`**：ReAct 循环配置，例如最大迭代次数 `[src/agentscope/agent/_agent.py:178]`。
- **`injection_config`**：用于将运行时状态（例如时间、任务）注入智能体上下文的配置 `[src/agentscope/agent/_agent.py:179]`。

来源：`[src/agentscope/agent/_agent.py:117-203]`、`[src/agentscope/agent/_config.py:51-165]`、`[src/agentscope/state/_state.py:32-203]`

---

## 2. 消息协议与内容块

AgentScope 中的通信使用 `Msg` 类 `[src/agentscope/message/_base.py:71]`。消息不是原始字符串，而是包含 `ContentBlock` 项的结构化列表 `[src/agentscope/message/_base.py:80]`。

### 内容块类型
- **`TextBlock`**：保存文本内容或输出片段 `[src/agentscope/message/_block.py:13]`。
- **`ThinkingBlock`**：包含模型的内部推理链或扩展思考输出 `[src/agentscope/message/_block.py:24]`。
- **`ToolCallBlock`**：表示模型请求调用特定工具，包含 JSON 参数和生命周期状态（`ToolCallState`）`[src/agentscope/message/_block.py:50]`。
- **`ToolResultBlock`**：存储工具执行的输出，同时支持文本分块和多模态数据 `[src/agentscope/message/_block.py:69]`。
- **`DataBlock`**：通过 `Base64Source` 或 `URLSource` 处理二进制媒体（图像、音频、视频）`[src/agentscope/message/_block.py:35]`。
- **`HintBlock`**：注入的上下文或系统提示，用于运行时通知或后台记忆检索 `[src/agentscope/message/_block.py:88]`。

`Msg` 类还包括 `id`、`created_at`、`metadata`、`usage`、`finished_at`、`finished_reason`、`structured_output` 和 `error` 字段，用于跟踪消息的生命周期和结果 `[src/agentscope/message/_base.py:84-117]`。

来源：`[src/agentscope/message/_base.py:71-117]`、`[src/agentscope/message/_block.py:13-96]`

---

## 3. ReAct 推理-行动循环与事件流

AgentScope 智能体通过由流式生成器方法驱动的自动化推理-行动（ReAct）循环来执行任务 `[src/agentscope/agent/_agent.py:290]`。执行过程会发出由 `EventType` 枚举定义的细粒度 `AgentEvent` 对象流 `[src/agentscope/event/_event.py:25]`。

### 事件流生命周期
标题："智能体事件流生命周期"
```mermaid
sequenceDiagram
    participant A as "Agent[_agent.py]"
    participant M as "ChatModelBase[_model_response.py]"
    participant E as "AgentEvent[_event.py]"
    
    A->>E: "EventType.REPLY_START"
    loop "ReAct Iteration"
        A->>E: "EventType.MODEL_CALL_START"
        M->>E: "EventType.THINKING_BLOCK_START / DELTA / END"
        M->>E: "EventType.TEXT_BLOCK_START / DELTA / END"
        M->>E: "EventType.TOOL_CALL_START / DELTA / END"
        A->>E: "EventType.MODEL_CALL_END"
        
        opt "Tool Execution"
            A->>E: "EventType.TOOL_RESULT_START"
            A->>E: "EventType.TOOL_RESULT_TEXT_DELTA / TOOL_RESULT_DATA_DELTA"
            A->>E: "EventType.TOOL_RESULT_END"
        end
        opt "Human-in-the-Loop"
            A->>E: "EventType.REQUIRE_USER_CONFIRM"
            User->>A: "UserConfirmResultEvent"
        end
        opt "External Execution"
            A->>E: "EventType.REQUIRE_EXTERNAL_EXECUTION"
            ExternalSystem->>A: "ExternalExecutionResultEvent"
        end
        opt "Context Compression"
            A->>E: "EventType.HINT_BLOCK"
        end
    end
    A->>E: "EventType.REPLY_END"
```
来源：`[src/agentscope/agent/_agent.py:36-66]`、`[src/agentscope/event/_event.py:25-68]`、`[tests/middleware_test.py:183-197]`、`[tests/hitl_user_confirmation_test.py:158-172]`、`[tests/compress_context_test.py:26-27]`

---

## 4. 中间件系统与钩子点

中间件（`MiddlewareBase`）允许开发者在不修改核心源代码的情况下拦截和修改智能体行为。

### 钩子点与洋葱模式
中间件在若干异步钩子点上采用洋葱模式包裹执行：
- **`on_reply`**：包裹整个回复生成生成器 `[src/agentscope/middleware/_base.py:68]`。
- **`on_reasoning`**：拦截模型推理周期 `[src/agentscope/middleware/_base.py:101]`。
- **`on_acting`**：拦截单个工具调用执行 `[src/agentscope/middleware/_base.py:124]`。
- **`on_model_call`**：拦截发往 `ChatModelBase` 的原始 API 请求 `[src/agentscope/middleware/_base.py:24]`。
- **`on_system_prompt`**：动态修改或扩展系统提示词 `[src/agentscope/middleware/_base.py:28]`。
- **`on_check_permission`**：拦截权限评估 `[src/agentscope/middleware/_base.py:170]`。
- **`on_compress_context`**：管理上下文压缩工作流 `[src/agentscope/middleware/_base.py:25]`。

来源：`[src/agentscope/middleware/_base.py:13-179]`、`[tests/middleware_test.py:43-123]`

---

## 5. 支撑性架构子系统

### 工具包与工具编排
`Toolkit` 类管理工具注册、模式生成（`get_tool_schemas()`）以及统一的异步/同步执行（`call_tool()`）。工具可以是通过 `FunctionTool` 包装的标准 Python 函数、外部工具或 MCP 工具。工具包还管理用于组织工具的工具组和用于加载技能的加载器。

### 工作区与沙箱化
工作区系统通过工作区基类子类提供沙箱化执行环境。它隔离文件系统变更、管理技能，并将工作区指令注入智能体运行时。卸载器接口用于将大数据（例如压缩上下文或工具结果）卸载到外部存储。

### 权限引擎
`PermissionEngine` 根据用户定义或默认的权限规则（`PermissionRule`）评估工具调用，返回 `PermissionDecision`（`ALLOW`、`DENY` 或 `ASK`）；当需要时，会触发人机协同（HITL）确认工作流 `[src/agentscope/agent/_agent.py:193]`、`[tests/agent_basic_test.py:46-56]`。

### 消息总线
在多智能体和部署服务中，跨会话和跨智能体的通信由 `MessageBus` 抽象中介（提供分布式 Redis 和内存代理的具体实现），负责实时事件广播和消息路由。

来源：`[src/agentscope/agent/_agent.py:106-193]`、`[tests/agent_basic_test.py:46-56]`

---

## 6. 组件交互架构

以下示意图将自然语言概念映射到代码库中精确的代码实体：

标题："AgentScope 2.0 核心实体映射"
```mermaid
graph TB
    subgraph "Execution_Space"
        Agent["Agent[_agent.py]"]
        ReActLoop["Agent._react_loop()"]
    end
    
    subgraph "Code_Entity_Space"
        Toolkit["Toolkit"]
        ChatModel["ChatModelBase"]
        PermissionEngine["PermissionEngine"]
        Workspace["WorkspaceBase"]
        Offloader["Offloader"]
    end
    
    subgraph "Data_Space"
        Msg["Msg[_base.py]"]
        ContentBlock["ContentBlock[_block.py]"]
        AgentState["AgentState[_state.py]"]
        ToolContext["ToolContext[_state.py]"]
        ReplyContext["ReplyContext[_state.py]"]
        ContextConfig["ContextConfig[_config.py]"]
        ReActConfig["ReActConfig[_config.py]"]
        ModelConfig["ModelConfig[_config.py]"]
        InjectionConfig["InjectionConfig[_config.py]"]
    end

    Agent --> ReActLoop
    Agent --> ChatModel
    Agent --> Toolkit
    Agent --> PermissionEngine
    Agent --> Workspace
    Agent --> Offloader
    Agent --> AgentState
    AgentState --> ToolContext
    AgentState --> ReplyContext
    Agent --> ContextConfig
    Agent --> ReActConfig
    Agent --> ModelConfig
    Agent --> InjectionConfig
    ReActLoop --> Msg
    Msg --> ContentBlock
    Toolkit --> ToolContext
    PermissionEngine --> ToolContext
    Workspace --> Offloader
```
来源：`[src/agentscope/agent/_agent.py:117-203]`、`[src/agentscope/message/_base.py:71-117]`、`[src/agentscope/message/_block.py:13-96]`、`[src/agentscope/state/_state.py:32-203]`、`[src/agentscope/agent/_config.py:51-165]`

标题："智能体运行时流程到代码的映射"
```mermaid
graph LR
    UserRequest["User Request (Msg)"] --> AgentReply["Agent.reply_stream()"]
    AgentReply --> ReActLoop["Agent._react_loop()"]
    ReActLoop --> ModelCall["ChatModelBase._call_api()"]
    ModelCall --> ToolCallBlock["ToolCallBlock"]
    ToolCallBlock --> PermissionCheck["PermissionEngine.check()"]
    PermissionCheck --> ToolkitCallTool["Toolkit.call_tool()"]
    ToolkitCallTool --> ToolExec["ToolBase.__call__()"]
    ToolExec --> ToolResultBlock["ToolResultBlock"]
    ReActLoop --> ContextCompression["Agent._compress_context()"]
    ContextCompression --> SummarySchema["SummarySchema[_config.py]"]
    AgentReply --> FinalMsg["Final Msg"]
```
来源：`[src/agentscope/agent/_agent.py:290-354]`、`[src/agentscope/agent/_config.py:9-49]`

### 核心概念到代码实体映射

| 概念 | 主要类 / 接口 | 文件路径 |
|---------|-------------------------|-----------|
| 中央编排器 | `Agent` | `[src/agentscope/agent/_agent.py:117]` |
| 工具管理 | `Toolkit` | `[src/agentscope/tool/_toolkit.py:66]` |
| 安全与权限 | `PermissionEngine` | `[src/agentscope/permission/_permission.py:13]` |
| 结构化消息 | `Msg` | `[src/agentscope/message/_base.py:71]` |
| 沙箱工作区 | `WorkspaceBase` | `[src/agentscope/workspace/_base.py:13]` |
| 事件流 | `EventType` / `AgentEvent` | `[src/agentscope/event/_event.py:25]` |
| 智能体状态 | `AgentState` | `[src/agentscope/state/_state.py:220]` |
| 工具上下文 | `ToolContext` | `[src/agentscope/state/_state.py:32]` |
| 回复上下文 | `ReplyContext` | `[src/agentscope/state/_state.py:182]` |
| 上下文配置 | `ContextConfig` | `[src/agentscope/agent/_config.py:51]` |

来源：`[src/agentscope/agent/_agent.py:73-203]`、`[src/agentscope/event/_event.py:25-68]`、`[src/agentscope/message/_base.py:71]`、`[src/agentscope/state/_state.py:32-229]`、`[src/agentscope/agent/_config.py:51-165]`

---

---

<!-- 2 -->
# 2 智能体系统
## 目的与范围

智能体系统是 AgentScope 的主要执行引擎，负责协调推理、行动、工具编排、安全权限以及智能体间通信。其核心是统一的 `Agent` 类 [src/agentscope/agent/_agent.py:117-118]()，该类执行 ReAct（Reasoning-Acting，推理-行动）循环，通过 `Toolkit` [src/agentscope/agent/_agent.py:201]() 分发工具调用，通过 `PermissionEngine` [src/agentscope/agent/_agent.py:193]() 强制执行权限，并使用 `AgentEvent` 协议 [src/agentscope/agent/_agent.py:36-66]() 流式传输执行遥测数据。

作为父页面，本节提供智能体子系统的高层架构概览。关于特定组件的深入技术细节，请参阅各自的子页面：
- [智能体类与 ReAct 循环](#2.1) — 记录 `Agent` 类构造函数参数、ReAct 推理-行动循环、通过 `reply_stream()` 进行流式传输，以及 `AgentEvent` 流（`EventType` 枚举，包括 `HintBlockEvent` 和 `CustomEvent` 在内的所有事件类型）。
- [智能体配置](#2.2) — 记录 `ContextConfig`（压缩比例、提示词）、`ReActConfig`（max_iters、并行工具调用、stop_on_reject、structured_output_grace_iters）、`ModelConfig`（回退模型、重试）、`InjectionConfig`（运行时状态注入：当前时间、任务、上下文警告、重复工具失败）、`SummarySchema` 以及 `InviteConfig`。
- [智能体状态与上下文](#2.3) — 说明 `AgentState`、`ToolContext`（activated_groups、read_file_cache、LRU 淘汰）[src/agentscope/state/_state.py:32-45]()、`Task` 模型，以及状态如何在智能体生命周期中传递。涵盖由 token 比例阈值触发的上下文压缩工作流。
- [消息协议与内容块](#2.4) — 记录 `Msg` 结构、所有内容块类型（`TextBlock`、`DataBlock`、`ToolCallBlock`、`ToolResultBlock`、`ThinkingBlock`、`HintBlock`）[src/agentscope/agent/_agent.py:74-90]()、来源类型（`URLSource`、`Base64Source`）、消息角色，以及 `append_event` 累积。
- [中间件系统](#2.5) — 解释 `MiddlewareBase`、钩子点（`on_reply`、`on_reasoning`、`on_acting`、`on_model_call`、`on_system_prompt`、`on_check_permission`、`on_compress_context`）、洋葱模式、`ToolOffloadMiddleware` 和 `ReplyBudgetControlMiddleware`。
- [权限系统](#2.6) — 记录 `PermissionEngine`、`PermissionContext`、`PermissionRule`、`PermissionDecision`（ALLOW/DENY/ASK）、`PermissionMode`（EXPLORE/ACCEPT_EDITS/BYPASS/DONT_ASK），以及如何为 Bash、Write、Read 和其他工具评估权限。
- [流水线、SOP 引擎与 A2A 智能体](#2.7) — 记录流水线抽象（`PipelineProtocol`、`PipelineBase`）、`GoalPipeline`（执行器/验证器循环）、SOP 子系统（`SOP`/`SOPStep` 定义、`SOPEngine`、`SOPRunState`/`SOPPhase`、`VerificationResult`），以及用于 Agent-to-Agent 协议互操作的 `A2AAgent`/`A2AState` [tests/a2a_agent_test.py:18-20]()。

来源：[src/agentscope/agent/_agent.py:36-118]()、[src/agentscope/state/_state.py:32-45]()、[tests/a2a_agent_test.py:18-20]()

---

## 架构与子系统映射

智能体架构将自然语言指令和模型输出与具体的代码子系统连接起来，包括状态管理、配置模式、工具包、中间件拦截和权限评估。

### 图 1：智能体高层组成
```mermaid
graph TB
    subgraph Natural_Language_And_Control_Flow
        UserReq["User Request / Prompt"] --> AgentReply["Agent.reply() / reply_stream()"]
    end

    subgraph Code_Entity_Space_Core_Agent
        Agent["class Agent (src/agentscope/agent/_agent.py)"]
        State["class AgentState (src/agentscope/state/_state.py)"]
        Config["Config Classes (src/agentscope/agent/_config.py)"]
    end

    subgraph Execution_Subsystems
        Toolkit["class Toolkit (src/agentscope/tool/)"]
        Middleware["class MiddlewareBase (src/agentscope/middleware/)"]
        Permission["class PermissionEngine (src/agentscope/permission/)"]
    end

    AgentReply --> Agent
    Agent --> State
    Agent --> Config
    Agent --> Toolkit
    Agent --> Middleware
    Agent --> Permission
```
来源：[src/agentscope/agent/_agent.py:117-195]()、[src/agentscope/agent/_config.py:9-52]()、[src/agentscope/state/__init__.py:4-6]()

### 图 2：ReAct 推理-行动循环到代码的映射
```mermaid
graph TB
    subgraph Natural_Language_Space
        UserPrompt["User Prompt & Task Instructions"] --> LLMReason["LLM Reasoning Phase"]
        LLMReason --> ToolIntent["Tool Execution Intent"]
        ToolOutput --> ToolResult["Natural Language & Data Results"]
    end

    subgraph Code_Entity_Space
        UserPrompt --> AgentReply["Agent.reply_stream() (src/agentscope/agent/_agent.py)"]
        AgentReply --> ModelCall["ChatModelBase._call_api() (src/agentscope/model/)"]
        ModelCall --> ToolkitExec["Toolkit.call_tool() (src/agentscope/tool/)"]
        ToolkitExec --> PermCheck["PermissionEngine.check() (src/agentscope/permission/)"]
        PermCheck --> ToolResult["ToolResponse / ToolChunk (src/agentscope/tool/)"]
    end
```
来源：[src/agentscope/agent/_agent.py:117-135]()、[src/agentscope/tool/_response.py:28-50]()

---

## 子系统概览

### 1. 智能体类与 ReAct 循环
`Agent` 类协调多步 ReAct 推理-行动循环 [src/agentscope/agent/_agent.py:117-118]()。通过 `reply()` 和 `reply_stream()`，它管理模型交互、处理工具调用，并产生实时的智能体事件（`AgentEvent`），例如 `ThinkingBlockStart`、`ToolCallStart` 和 `RequireUserConfirmEvent` [src/agentscope/agent/_agent.py:36-66]()。完整细节请参阅[智能体类与 ReAct 循环](#2.1)。

来源：[src/agentscope/agent/_agent.py:36-66]()、[src/agentscope/agent/_agent.py:117-118]()

### 2. 智能体配置
智能体通过专用的 Pydantic 模型进行配置 [src/agentscope/agent/_config.py:4-52]()：
- `ContextConfig`：管理 token 压缩阈值（`trigger_ratio`、`reserve_ratio`）和摘要模式（`SummarySchema`）[src/agentscope/agent/_config.py:9-64]()。它还包含 `context_buffer_ratio`，用于在即将发生压缩时警告智能体 [src/agentscope/agent/_config.py:66-77]()。
- `ReActConfig`：控制迭代限制和运行时行为 [src/agentscope/agent/_agent.py:178]()。
- `ModelConfig`：定义模型参数和回退设置 [src/agentscope/agent/_agent.py:176]()。
- `InjectionConfig`：管理运行时状态注入，如实际时间和任务列表 [src/agentscope/agent/_agent.py:179]()。

关于详细的配置参数，请参阅[智能体配置](#2.2)。

来源：[src/agentscope/agent/_config.py:9-145]()、[src/agentscope/agent/_agent.py:176-179]()

### 3. 智能体状态与上下文
状态管理由 `AgentState` 及相关上下文容器（`ToolContext`、`TaskContext`、`ReplyContext`）处理 [src/agentscope/state/__init__.py:4-6]()。`ToolContext` 维护已激活的工具组、文件缓存和 LRU 淘汰策略 [src/agentscope/state/_state.py:32-45]()。当 token 使用量超过配置阈值时，上下文压缩工作流会自动触发 [src/agentscope/agent/_config.py:57-60]()。

`ToolContext` 中的 `ReadCacheEntry` [src/agentscope/state/_state.py:23-29]() 存储文件内容、修改时间和大小，以便 `Read`、`Write` 和 `Edit` 等工具高效访问 [tests/builtin_file_cache_test.py:21-23]()。`cache_file` 和 `get_cache` 方法管理此 LRU 缓存，确保正确处理已过期或已删除的文件 [src/agentscope/state/_state.py:90-154]()。详情请参阅[智能体状态与上下文](#2.3)。

来源：[src/agentscope/state/__init__.py:4-6]()、[src/agentscope/state/_state.py:23-45]()、[src/agentscope/state/_state.py:90-154]()、[src/agentscope/agent/_config.py:57-60]()、[tests/builtin_file_cache_test.py:21-23]()

### 4. 消息协议与内容块
对话历史依赖于 `Msg` 抽象和丰富的内容块，包括 `TextBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`、`DataBlock`（含 `URLSource` 和 `Base64Source`）以及 `HintBlock` [src/agentscope/agent/_agent.py:74-90]()。这些内容块允许对模型思考、工具输入和多模态数据进行细粒度跟踪。`_json_loads_with_repair` 工具函数 [src/agentscope/_utils/_common.py:33]() 用于稳健地解析和修复工具调用的 JSON 参数，确保类型与工具的模式一致 [tests/tool_argument_repair_test.py:61-80]()。详情请参阅[消息协议与内容块](#2.4)。

来源：[src/agentscope/agent/_agent.py:74-90]()、[src/agentscope/_utils/_common.py:33]()

### 5. 中间件系统
中间件架构（`MiddlewareBase`）使用洋葱模式包装智能体执行钩子（`on_reply`、`on_reasoning`、`on_acting`、`on_model_call`、`on_system_prompt`、`on_check_permission`、`on_compress_context`）。内置中间件包括上下文卸载和回复预算控制。中间件可以拦截和修改事件，甚至可以吞掉 `ReplyEndEvent`，以在单次回复中强制进行额外的推理轮次 [tests/middleware_test.py:125-147]()。详情请参阅[中间件系统](#2.5)。

来源：[src/agentscope/middleware/_base.py:13-53]()、[tests/middleware_test.py:125-147]()

### 6. 权限系统
安全与保障通过 `PermissionEngine` 强制执行，它根据 `PermissionContext` 评估 `PermissionRule` 对象，在各种权限模式下产生 `PermissionDecision` 结果（ALLOW、DENY、ASK）[src/agentscope/agent/_agent.py:99-104]()。详情请参阅[权限系统](#2.6)。

来源：[src/agentscope/agent/_agent.py:99-104]()

### 7. 流水线、SOP 引擎与 A2A 智能体
高级工作流使用执行流水线（`PipelineProtocol`、`PipelineBase`，以及用于执行器-验证器循环的 `GoalPipeline`）、SOP 子系统（`SOPEngine`），以及用于 Agent-to-Agent 协议互操作的 `A2AAgent` [tests/a2a_agent_test.py:18-20]()。详情请参阅[流水线、SOP 引擎与 A2A 智能体](#2.7)。

来源：[tests/a2a_agent_test.py:18-20]()

---

---

<!-- 2.1 -->
# 2.1 智能体类与 ReAct 循环
## 目的与范围

本页面提供关于统一 `Agent` 类架构（`[src/agentscope/agent/_agent.py:117-197]`）、其构造函数参数、配置模型（`[src/agentscope/agent/_config.py:51-165]`）、状态与工具上下文、通过 `reply()` 与 `reply_stream()` 执行的推理-行动（ReAct）循环，以及事件驱动的 `AgentEvent` 流（`[src/agentscope/event/_event.py:25-68]`）的完整技术细节。

来源：`[src/agentscope/agent/_agent.py:117-197]`、`[src/agentscope/agent/_config.py:51-165]`

---

## 智能体类架构

`Agent` 类集成了模型推理、通过 `Toolkit` 进行的工具执行、通过 `PermissionEngine` 进行的权限控制（`[src/agentscope/agent/_agent.py:193-195]`），以及通过 `AgentState` 进行的状态管理（`[src/agentscope/agent/_agent.py:174-175]`）。

### 构造函数参数

智能体构造函数（`[src/agentscope/agent/_agent.py:121-135]`）接受以下配置参数：

| 参数 | 类型 | 描述 |
| :--- | :--- | :--- |
| `name` | `str` | 唯一的智能体标识符（`[src/agentscope/agent/_agent.py:172-172]`）。 |
| `system_prompt` | `str` | 智能体行为的基础指令（`[src/agentscope/agent/_agent.py:173-173]`）。 |
| `model` | `ChatModelBase` | 用于生成内容的聊天模型/LLM 实例（`[src/agentscope/agent/_agent.py:174-174]`）。 |
| `toolkit` | `Toolkit \| None` | 包含函数、MCP 和技能的工具集合（`[src/agentscope/agent/_agent.py:202-202]`）。 |
| `middlewares` | `list[MiddlewareBase] \| None` | 修改智能体执行钩子的拦截器（`[src/agentscope/agent/_agent.py:127-127]`）。 |
| `state` | `AgentState \| None` | 持久化的对话记忆以及工具/权限状态（`[src/agentscope/agent/_agent.py:175-175]`）。 |
| `offloader` | `Offloader \| None` | 用于后台持久化的上下文卸载器（`[src/agentscope/agent/_agent.py:197-197]`）。 |
| `model_config` | `ModelConfig \| None` | 回退模型和重试配置（`[src/agentscope/agent/_agent.py:177-177]`）。 |
| `context_config` | `ContextConfig \| None` | 上下文与工具结果压缩的设置（`[src/agentscope/agent/_agent.py:178-178]`）。 |
| `react_config` | `ReActConfig \| None` | 推理-行动循环执行边界的设置（`[src/agentscope/agent/_agent.py:179-179]`）。 |
| `injection_config` | `InjectionConfig \| None` | 运行时状态与上下文注入策略（`[src/agentscope/agent/_agent.py:180-180]`）。 |

来源：`[src/agentscope/agent/_agent.py:121-197]`、`[src/agentscope/agent/_config.py:51-165]`

### 智能体实体与逻辑映射

此图将高层智能体架构概念映射到代码库中具体的代码实体，在自然语言空间与代码实体空间之间架起桥梁。

标题："Agent Entity and Logic Map"
```mermaid
graph TD
    subgraph "Code Entity Space"
        Agent["Agent(src/agentscope/agent/_agent.py)"]
        AgentState["AgentState(src/agentscope/state/_state.py)"]
        PermissionEngine["PermissionEngine(src/agentscope/permission/_engine.py)"]
        Toolkit["Toolkit(src/agentscope/tool/_toolkit.py)"]
        ReActConfig["ReActConfig(src/agentscope/agent/_config.py)"]
        ChatModelBase["ChatModelBase(src/agentscope/model/_base.py)"]
    end

    subgraph "Natural Language Space"
        AgentConcept["Autonomous Agent"]
        MemoryConcept["Conversation History and State"]
        PermissionConcept["Tool Permissions and HITL"]
        ToolConcept["Available Tools and MCPs"]
        LoopConcept["ReAct Reasoning Loop"]
    end

    AgentConcept --> Agent
    MemoryConcept --> AgentState
    PermissionConcept --> PermissionEngine
    ToolConcept --> Toolkit
    LoopConcept --> Agent

    Agent --> AgentState
    Agent --> PermissionEngine
    Agent --> Toolkit
    Agent --> ReActConfig
    Agent --> ChatModelBase
```

来源：`[src/agentscope/agent/_agent.py:118-197]`、`[src/agentscope/agent/_config.py:51-165]`

---

## ReAct 推理-行动循环与 `reply_stream()`

`Agent` 的执行周期遵循 ReAct（推理与行动）循环，通过 `reply()` 调用或通过 `reply_stream()` 流式执行。

### 执行流程

1.  **输入接收**：传入的消息（`Msg`）或控制事件被追加到 `self.state.context`。
2.  **运行时状态注入**：基于 `InjectionConfig` 注入实际时间、活动任务和上下文边界（`[src/agentscope/agent/_agent.py:180-180]`）。
3.  **上下文检查与压缩**：将 token 计数与 `ContextConfig` 阈值进行比较，触发上下文摘要或截断（`[src/agentscope/agent/_config.py:57-65]`）。
4.  **模型推理阶段**：调用底层 LLM 提供方（`ChatModelBase`），流式输出推理块（`ThinkingBlock`）、文本块（`TextBlock`）和工具调用块（`ToolCallBlock`）（`[src/agentscope/message/_base.py:70-91]`）。
5.  **工具执行与权限验证**：通过 `Toolkit` 处理工具调用，经由 `PermissionEngine` 验证操作（`[src/agentscope/agent/_agent.py:193-195]`），并处理人机协同确认或外部执行中断。
6.  **迭代控制**：循环直到模型完成或超过 `max_iters`，此时抛出 `ExceedMaxItersEvent`（`[src/agentscope/event/_event.py:57-58]`）。

标题："ReAct Loop Sequence"
```mermaid
sequenceDiagram
    participant Agent as "Agent(src/agentscope/agent/_agent.py)"
    participant Model as "ChatModelBase"
    participant Toolkit as "Toolkit"
    participant AgentState as "AgentState"

    loop "ReAct Loop (max_iters)"
        Agent->>Model: "generate_response(context)"
        Model-->>Agent: "ThinkingBlock and ToolCallBlocks"
        Agent->>AgentState: "Append AssistantMsg"

        rect transparent
            Note right of Agent: "Acting Phase"
            Agent->>Toolkit: "call_tool(tool_calls)"
            Toolkit-->>Agent: "ToolResultBlocks"
        end

        Agent->>AgentState: "Append ToolResultBlocks to context"
    end
    Agent->>Agent: "Generate Final Text Response"
```

来源：`[src/agentscope/agent/_agent.py:118-197]`、`[src/agentscope/agent/_config.py:51-165]`、`[src/agentscope/event/_event.py:25-68]`

### ReAct 循环到代码空间的映射

此图将 ReAct 循环的自然语言执行阶段映射到实现它们的代码方法和事件结构。

标题："ReAct Execution to Code Entity Mapping"
```mermaid
graph TD
    subgraph "Code Entity Space"
        ReplyMethod["Agent.reply_stream()(src/agentscope/agent/_agent.py)"]
        EventStream["AgentEventStream(src/agentscope/event/_event.py)"]
        ModelCall["ChatModelBase._call_api()(src/agentscope/model/_base.py)"]
        ToolExecution["Toolkit.call_tool()(src/agentscope/tool/_toolkit.py)"]
        StateManagement["AgentState(src/agentscope/state/_state.py)"]
    end

    subgraph "Natural Language Space"
        NLInput["Receive User Message"]
        NLReason["Model Reasoning & Generation"]
        NLAct["Tool Execution & Verification"]
        NLEventEmit["Emit Execution Events"]
    end

    NLInput --> ReplyMethod
    NLReason --> ModelCall
    NLAct --> ToolExecution
    NLEventEmit --> EventStream

    ReplyMethod --> StateManagement
    ModelCall --> EventStream
    ToolExecution --> EventStream
```

来源：`[src/agentscope/agent/_agent.py:118-197]`、`[src/agentscope/event/_event.py:25-68]`

---

## 流式传输与 AgentEvents

`reply_stream()` 暴露一个异步生成器，产出类型为 `AgentEvent` 或 `Msg` 的条目（`[src/agentscope/middleware/_base.py:68-95]`）。这种事件驱动模型将内部执行步骤与下游显示渲染器和 API 解耦。

### 事件架构与代码空间映射

此图将事件流式传输实体映射到 `[src/agentscope/event/_event.py:25-82]` 中的底层实现类。

标题："Agent Event Hierarchy"
```mermaid
classDiagram
    class EventType {
        <<enumeration>>
        REPLY_START
        MODEL_CALL_START
        TEXT_BLOCK_DELTA
        TOOL_CALL_START
        TOOL_RESULT_END
        HINT_BLOCK
        CUSTOM
    }

    class EventBase {
        +str id
        +str created_at
        +dict metadata
    }

    EventBase <|-- ReplyStartEvent
    EventBase <|-- TextBlockDeltaEvent
    EventBase <|-- ToolCallStartEvent
    EventBase <|-- HintBlockEvent
    EventBase <|-- CustomEvent
```

来源：`[src/agentscope/event/_event.py:25-68]`、`[src/agentscope/event/_event.py:69-82]`

### 关键事件类型

`EventType` 枚举（`[src/agentscope/event/_event.py:25-68]`）定义了智能体执行期间发出的完整状态集合：

| 事件类别 | 枚举值 | 描述 |
| :--- | :--- | :--- |
| **生命周期** | `REPLY_START`、`REPLY_END` | 单次回复轮次的边界（`[src/agentscope/event/_event.py:28-30]`）。 |
| **模型交互** | `MODEL_CALL_START`、`MODEL_CALL_END` | 跟踪 LLM 调用、延迟和 token 指标（`[src/agentscope/event/_event.py:31-33]`）。 |
| **内容流** | `TEXT_BLOCK_*`、`THINKING_BLOCK_*`、`DATA_BLOCK_*` | 文本、推理和多模态载荷的增量变化（`[src/agentscope/event/_event.py:34-47]`）。 |
| **工具执行** | `TOOL_CALL_*`、`TOOL_RESULT_*` | 工具调用与执行结果的生命周期和增量输出（`[src/agentscope/event/_event.py:48-56]`）。 |
| **人机协同与控制** | `REQUIRE_USER_CONFIRM`、`REQUIRE_EXTERNAL_EXECUTION`、`USER_CONFIRM_RESULT`、`USER_INTERRUPT` | 人机协同与外部执行的中断及响应（`[src/agentscope/event/_event.py:59-64]`）。 |
| **专用** | `HINT_BLOCK`、`CUSTOM`、`EXCEED_MAX_ITERS` | 注入的系统提示（`HintBlockEvent`）、用户定义的自定义事件（`CustomEvent`）和限制（`[src/agentscope/event/_event.py:46-67]`）。 |

来源：`[src/agentscope/event/_event.py:25-68]`、`[src/agentscope/event/_event.py:69-126]`

---

---

<!-- 2.2 -->
# 2.2 智能体配置
## 目的与范围

本页面记录 AgentScope 2.0 中 `Agent` 类的配置系统 [src/agentscope/agent/_agent.py:117-189]()。配置被组织为 `src/agentscope/agent/_config.py` 中定义的模块化 Pydantic 模型：`ContextConfig` 用于记忆管理和压缩，`ReActConfig` 用于推理-行动循环控制，`ModelConfig` 用于执行弹性，`InjectionConfig` 用于运行时状态感知，`InviteConfig` 用于跨团队智能体借用，以及 `SummarySchema` 用于结构化记忆摘要 [src/agentscope/agent/_config.py:1-249]()。

来源：[src/agentscope/agent/_agent.py:117-189]()、[src/agentscope/agent/_config.py:1-249]()

---

## 配置架构与初始化

`Agent` 类在 `Agent.__init__()` 中实例化时聚合这些配置模式 [src/agentscope/agent/_agent.py:120-190]()。这种模块化设计确保实例级隔离，使 `max_iters` 或 `trigger_ratio` 等参数不会泄漏到全局状态中 [tests/agent_basic_test.py:143-184]()。

标题："AgentConfigurationComponentMap"
```mermaid
graph TD
    Agent["Agent (src/agentscope/agent/_agent.py)"]
    
    subgraph "Configuration Entities (src/agentscope/agent/_config.py)"
        ContextConfig["ContextConfig"]
        ReActConfig["ReActConfig"]
        ModelConfig["ModelConfig"]
        InviteConfig["InviteConfig"]
        InjectionConfig["InjectionConfig"]
        SummarySchema["SummarySchema"]
    end

    Agent -->|"owns"| ContextConfig
    Agent -->|"owns"| ReActConfig
    Agent -->|"owns"| ModelConfig
    Agent -->|"owns"| InviteConfig
    Agent -->|"owns"| InjectionConfig
    ContextConfig -->|"uses_schema_from"| SummarySchema
```
来源：[src/agentscope/agent/_agent.py:120-190]()、[src/agentscope/agent/_config.py:1-249]()、[tests/agent_basic_test.py:143-184]()

---

## ContextConfig 与 SummarySchema

`ContextConfig` 管理上下文窗口阈值、压缩触发条件和回退机制 [src/agentscope/agent/_config.py:51-165]()。

### 参数

| 参数 | 类型 | 默认值 | 描述 |
|-----------|------|---------|-------------|
| `trigger_ratio` | `float` | `0.8` | 触发压缩的最大上下文长度 token 阈值比例（$0 < \text{trigger\_ratio} \le 0.9$）[src/agentscope/agent/_config.py:57-60]()。 |
| `reserve_ratio` | `float` | `0.1` | 压缩后要保留的 token 目标比例（$0 < \text{reserve\_ratio} < \text{trigger\_ratio}$）[src/agentscope/agent/_config.py:62-64]()。 |
| `context_buffer_ratio` | `float` | `0.2` | 位于 `trigger_ratio` 之前的缓冲区，用于警告智能体即将发生压缩 [src/agentscope/agent/_config.py:66-77]()。 |
| `compression_prompt` | `str` | `<system-hint>...` | 引导模型生成结构化续接摘要的提示词 [src/agentscope/agent/_config.py:82-108]()。 |
| `summary_template` | `str` | `<system-info>...` | 将结构化摘要渲染回智能体上下文的模板 [src/agentscope/agent/_config.py:119-132]()。 |
| `summary_schema` | `dict` | `SummarySchema` | 从 `SummarySchema` 派生的 JSON 模式，用于强制结构化输出 [src/agentscope/agent/_config.py:140-144]()。 |
| `tool_result_limit` | `int` | `50000` | 单个工具输出的 token 限制，以防止上下文突发膨胀 [src/agentscope/agent/_config.py:146-154]()。 |
| `compression_fallback_to_truncation` | `bool` | `True` | 若摘要生成失败则截断最旧上下文的后备行为 [src/agentscope/agent/_config.py:156-164]()。 |

来源：[src/agentscope/agent/_config.py:51-164]()

### SummarySchema 定义

`SummarySchema` 通过 Pydantic 强制进行结构化记忆浓缩 [src/agentscope/agent/_config.py:9-50]()。

| 字段 | 描述 |
|-------|-------------|
| `task_overview` | 用户的核心请求、约束条件和成功标准 [src/agentscope/agent/_config.py:12-17]()。 |
| `current_state` | 已完成的动作、修改的文件和产出的工件 [src/agentscope/agent/_config.py:18-24]()。 |
| `important_discoveries` | 技术约束、决策和已解决的错误 [src/agentscope/agent/_config.py:25-32]()。 |
| `next_steps` | 具体的剩余操作、阻碍因素和优先级 [src/agentscope/agent/_config.py:33-38]()。 |
| `context_to_preserve` | 用户偏好、领域细节和已做出的承诺 [src/agentscope/agent/_config.py:40-48]()。 |

来源：[src/agentscope/agent/_config.py:9-50]()、[tests/compress_context_test.py:108-160]()

---

## ReActConfig、ModelConfig、InjectionConfig 与 InviteConfig

### ReActConfig
控制 `Agent` 中推理-行动执行循环的参数 [src/agentscope/agent/_agent.py:117-190]()。
- `max_iters`：每次回复执行的最大推理-行动迭代次数（默认 `20`）。
- `parallel_tool_calls`：启用对单轮中发出的多个工具调用进行并发执行（默认 `True`）。
- `stop_on_reject`：若 `PermissionEngine` 拒绝了某个工具调用，则停止 ReAct 循环（默认 `False`）。
- `structured_output_grace_iters`：允许用于修正结构化模式格式错误的宽限轮次（默认 `2`）。

来源：[src/agentscope/agent/_config.py:167-190]()

### ModelConfig
定义用于模型调用弹性和错误恢复的执行参数 [src/agentscope/model/_model.py:68-73]()。
- `max_retries`：在对主模型 API 调用失败转移之前进行的重试次数（默认 `0`）。
- `fallback_model`：当主模型失败或耗尽重试时调用的备用 `ChatModelBase` 实例（默认 `None`）。

来源：[src/agentscope/agent/_config.py:192-204]()

### InjectionConfig
管理环境元数据（实际时间、活动任务列表、上下文 token 压力）如何注入到智能体上下文流中 [src/agentscope/agent/_agent.py:166-170]()。
- `inject_runtime_state`：启用时间和任务状态的自动注入（默认 `True`）。
- `timezone`：时间注入期间使用的参考时区（默认 `UTC`）。
- `context_buffer_ratio`：为保持向后兼容而保留，已被 `ContextConfig.context_buffer_ratio` 取代 [src/agentscope/agent/_agent.py:180-189]()。

来源：[src/agentscope/agent/_agent.py:166-189]()、[src/agentscope/agent/_config.py:206-226]()

### InviteConfig
控制智能体实例是否可以通过 `AgentInvite` 工具机制被其他团队发现和借用 [6.5]。
- `invitable`：布尔标志，指示在跨智能体共享池中的可见性（默认 `False`）。
- `invite_description`：向团队负责人描述该智能体具体能力的语义文本（默认 `""`）。

来源：[src/agentscope/agent/_config.py:228-249]()

---

## 实现与数据流

配置参数决定了 `Agent.reply_stream()` 及底层辅助函数内的运行时控制流 [src/agentscope/agent/_agent.py:117-190]()。

标题："ConfigurationDrivenDataFlow"
```mermaid
sequenceDiagram
    participant Agent as "Agent (src/agentscope/agent/_agent.py)"
    participant ContextConfig as "ContextConfig (src/agentscope/agent/_config.py)"
    participant ModelConfig as "ModelConfig (src/agentscope/agent/_config.py)"
    participant InjectionConfig as "InjectionConfig (src/agentscope/agent/_config.py)"
    participant ChatModelBase as "ChatModelBase (src/agentscope/model/_model.py)"

    Agent->>Agent: "reply_stream() starts"
    Agent->>InjectionConfig: "Check inject_runtime_state"
    alt "inject_runtime_state is True"
        Agent->>Agent: "_inject_runtime_state()"
        Agent->>InjectionConfig: "Get timezone"
        Agent->>Agent: "Inject HintBlock with current time/tasks"
    end

    Agent->>ContextConfig: "Check context length vs trigger_ratio"
    alt "Tokens > trigger_ratio"
        Agent->>ContextConfig: "Get compression_prompt & summary_schema"
        Agent->>ChatModelBase: "_call_api_with_structured_output()"
        Agent->>Agent: "Replace history with summary_template"
    end

    loop "ReAct Loop (up to ReActConfig.max_iters)"
        Agent->>ModelConfig: "Get max_retries"
        Agent->>ChatModelBase: "call_api()"
        alt "API Error"
            Agent->>ModelConfig: "Check fallback_model"
            Agent->>ChatModelBase: "call_api(fallback_model)"
        end
        Agent->>Agent: "Execute tools via Toolkit"
    end
```
来源：[src/agentscope/agent/_agent.py:117-190]()、[src/agentscope/agent/_config.py:51-164]()、[src/agentscope/agent/_config.py:167-249]()、[tests/agent_injection_test.py:141-156]()

### 验证逻辑

配置一致性在初始化期间通过 `self._validate_configs()` 进行验证 [src/agentscope/agent/_agent.py:190]()。例如，`ContextConfig` 验证 `reserve_ratio` 严格小于 `trigger_ratio`，以防止压缩窗口阈值发生重叠 [src/agentscope/agent/_config.py:62-64]()。不一致的比例设置会抛出 `ValueError` [tests/agent_basic_test.py:185-199]()。

来源：[src/agentscope/agent/_agent.py:117-190]()、[src/agentscope/agent/_config.py:51-165]()、[tests/agent_basic_test.py:185-199]()

---

---

<!-- 2.3 -->
# 2.3 智能体状态与上下文
本页面详细介绍 AgentScope 如何管理智能体记忆、工具执行状态、任务跟踪以及上下文窗口优化。内容涵盖 `AgentState` 数据容器、`ToolContext`（包括已激活的工具组和 LRU 文件缓存）、`Task` 模型，以及自动化的上下文压缩工作流。

来源：`[src/agentscope/state/_state.py:1-203]`、`[src/agentscope/state/_task.py:1-39]`、`[src/agentscope/agent/_config.py:1-165]`

---

## 智能体状态架构

智能体的状态封装在 `AgentState` 类中（`[src/agentscope/state/_state.py:2-203]`），它是智能体在整个会话生命周期中持久信息的主要数据容器。

### AgentState 模型
`AgentState` 跟踪对话历史、任务进度、权限以及文件/工具上下文。当 `Agent` 初始化时，它会采用已有的状态或实例化一个新状态。每个状态对象都绑定到一个会话标识符。

| 属性 | 类型 | 描述 |
|-----------|------|-------------|
| `context` | `list[Msg]` | 包含所有消息块的顺序对话历史。 |
| `summary` | `str \| list` | 先前上下文的压缩摘要，会被前置到 LLM 提示词中。 |
| `tasks_context` | `TaskContext` | 跟踪目标与执行状态的 `Task` 对象集合（`[src/agentscope/state/_state.py:175-180]`）。 |
| `tool_context` | `ToolContext` | 工具的执行状态，包括活动组和文件缓存（`[src/agentscope/state/_state.py:32-44]`）。 |
| `permission_context` | `PermissionContext` | 权限引擎用于评估工具访问权限的状态（`[src/agentscope/state/_state.py:20-21]`）。 |
| `reply_context` | `ReplyContext` | 跟踪当前活动回复的状态（ID、迭代次数、结构化模式）（`[src/agentscope/state/_state.py:182-196]`）。 |

**图：状态与上下文代码实体映射**

```mermaid
classDiagram
    class Agent {
        +str name
        +AgentState state
        +Toolkit toolkit
        +reply_stream(inputs)
    }
    class AgentState {
        +list~Msg~ context
        +ReplyContext reply_context
        +ToolContext tool_context
        +TaskContext tasks_context
        +str session_id
        +str summary
    }
    class ReplyContext {
        +str reply_id
        +int cur_iter
        +Type~BaseModel~ structured_schema
        +dict structured_output
    }
    class ToolContext {
        +int max_cache_files
        +float max_cache_bytes
        +list~ReadCacheEntry~ read_file_cache
        +list~str~ activated_groups
        +get_cache(file_path, mtime)
        +cache_file(file_path, lines, mtime)
        +clean_file_cache(reserved_file_paths)
    }
    class TaskContext {
        +list~Task~ tasks
    }
    class Task {
        +str id
        +str subject
        +str state
        +list~str~ blocked_by
    }
    class ReadCacheEntry {
        +list~str~ lines
        +float updated_at
        +float bytes
        +str file_path
    }
    Agent --> AgentState : "holds"
    AgentState *-- ReplyContext : "contains"
    AgentState *-- ToolContext : "contains"
    AgentState *-- TaskContext : "contains"
    TaskContext *-- Task : "manages"
    ToolContext *-- ReadCacheEntry : "caches"
```

来源：`[src/agentscope/state/_state.py:23-203]`、`[src/agentscope/agent/_agent.py:117-194]`

---

## ToolContext 与 LRU 文件缓存

`ToolContext` 模型（`[src/agentscope/state/_state.py:32-44]`）维护与工具相关的运行时状态：

1.  **已激活组（`activated_groups`）**：跟踪当前为智能体启用了哪些工具组（`[src/agentscope/state/_state.py:42-44]`）。
2.  **读取文件缓存（`read_file_cache`）**：为文件读取工具（`Read`、`Write`、`Edit`）设计的缓存，用于避免冗余的文件系统操作和 token 开销（`[src/agentscope/state/_state.py:39-40]`）。
3.  **LRU 淘汰**：当突破 `max_cache_files`（默认 `100`）或 `max_cache_bytes`（默认 `25000` KB）阈值时，实施最近最少使用（LRU）淘汰（`[src/agentscope/state/_state.py:35-38]`、`[src/agentscope/state/_state.py:132-144]`）。
4.  **缓存验证**：`get_cache` 方法通过 `aiofiles.os.path.getmtime` 验证文件修改时间戳（`mtime`），以确保条目与底层文件系统保持一致（`[src/agentscope/state/_state.py:46-88]`）。

来源：`[src/agentscope/state/_state.py:23-174]`、`[tests/builtin_file_cache_test.py:1-197]`

---

## Task 模型

任务模型跟踪分配给智能体或由智能体创建的工作项。通过 `TaskContext`（`[src/agentscope/state/_state.py:175-180]`）和 `Task` 定义（`[src/agentscope/state/_task.py:10-39]`）进行管理，任务跟踪 `subject`、`description`、`state`（`pending`、`in_progress`、`completed`）、负责人和依赖关系（`blocks`、`blocked_by`）等元数据（`[src/agentscope/state/_task.py:25-38]`）。

工具在执行期间直接与 `AgentState.tasks_context` 交互。

来源：`[src/agentscope/state/_state.py:175-180]`、`[src/agentscope/state/_task.py:1-39]`

---

## 上下文压缩工作流

当对话增长到超出 LLM 的上下文窗口时，AgentScope 会基于 `ContextConfig` 中设置的阈值触发自动化压缩工作流。

### 配置参数
*   `trigger_ratio`：触发压缩的 token 比例（默认 `0.8`）。
*   `reserve_ratio`：要保留且不压缩的近期 token 比例（默认 `0.1`）。
*   `context_buffer_ratio`：位于 `trigger_ratio` 之前的缓冲区（默认 `0.2`），在此区域会通知智能体压缩即将到来，若启用了 `CompressContext` 工具，智能体便可自行压缩。
*   `compression_prompt`：用于引导压缩模型生成摘要的提示词。
*   `summary_template`：向智能体呈现压缩摘要的字符串模板。
*   `summary_schema`：结构化 Pydantic 模式（`SummarySchema`），强制生成的摘要涵盖 `task_overview`、`current_state`、`important_discoveries`、`next_steps` 和 `context_to_preserve`。
*   `compression_fallback_to_truncation`：若为 `True`（默认值），则在摘要生成失败时回退为截断最旧的上下文。

**图：上下文压缩数据流**

```mermaid
sequenceDiagram
    participant AG as "Agent._prepare_model_input"
    participant CC as "ContextConfig"
    participant MD as "ChatModelBase"
    participant ST as "AgentState"

    AG->>MD: "count_tokens(system_prompt + context)"
    MD-->>AG: "total_tokens"
    
    alt total_tokens > trigger_ratio * max_tokens
        AG->>AG: "_split_context_for_compression()"
        Note right of AG: "Splits history into ToCompress and ToReserve"
        
        AG->>MD: "_call_api_with_structured_output(SummarySchema)"
        MD-->>AG: "StructuredResponse (SummarySchema)"
        
        AG->>ST: "Update state.summary via summary_template"
        AG->>ST: "Prune old messages, keep ToReserve"
    end
    
    AG->>MD: "Call model with summary + reserved context"
```

来源：`[src/agentscope/agent/_config.py:1-165]`、`[src/agentscope/agent/_agent.py:1-1500]`

---

## 工具结果截断与卸载

大型工具输出可能淹没上下文窗口。AgentScope 通过大小限制和卸载器来解决此问题：
*   `ContextConfig.tool_result_limit`（默认 `50000` token）限制单个工具结果的大小。
*   溢出的结果会被拦截，推送到卸载器（例如由工作区支持的存储），并在消息上下文中替换为指针标记。

来源：`[src/agentscope/agent/_config.py:1-165]`、`[src/agentscope/agent/_agent.py:1280-1320]`

---

---

<!-- 2.4 -->
# 2.4 消息协议与内容块
本页详细说明 AgentScope 2.0 中的消息协议与内容块系统。内容涵盖 `Msg` 的结构定义、所有可用的 `ContentBlock` 类型、来源（source）类型、基于角色的约束，以及通过 `append_event` 实现的事件驱动累积。

## 概述

AgentScope 采用基于块的架构，其中每条消息都是一组结构化 `ContentBlock` 对象的集合。该设计实现了：

- **类型安全的通信**：每个块都使用 Pydantic 定义了严格的 schema [src/agentscope/message/_block.py:11-184]()。
- **流式粒度**：消息可以通过针对特定块的事件进行增量更新 [src/agentscope/message/_base.py:211-224]()。
- **智能体推理**：在消息生命周期中显式支持 "Thinking" 与 "Tool Call" 状态 [src/agentscope/message/_block.py:26-53]()、[src/agentscope/message/_block.py:138-183]()。
- **基于角色的校验**：消息根据发送者的角色（`user`、`assistant` 或 `system`）强制执行约束 [src/agentscope/message/_base.py:120-130]()。

来源：[src/agentscope/message/_block.py:11-184]()、[src/agentscope/message/_base.py:120-224]()

## Msg 结构

`Msg` 类是信息交换的基本单元，继承自 Pydantic 的 `BaseModel` [src/agentscope/message/_base.py:70]()。

### 消息角色与约束
AgentScope 通过 `validate_role_content` 依据消息角色对内容块实施严格校验 [src/agentscope/message/_base.py:120-130]()：

| 角色 | 允许的块类型 | 逻辑 / 引用 |
| :--- | :--- | :--- |
| `user` | `TextBlock`、`DataBlock` | `_assert_user_content_blocks` [src/agentscope/message/_base.py:32-40]() |
| `system` | `TextBlock` | `_assert_system_content_blocks` [src/agentscope/message/_base.py:41-48]() |
| `assistant` | 所有类型（`text`、`thinking`、`tool_call`、`tool_result`、`data`、`hint`） | 无严格限制 [src/agentscope/message/_base.py:127-128]() |

来源：[src/agentscope/message/_base.py:32-130]()

### 核心属性
| 属性 | 类型 | 描述 |
| :--- | :--- | :--- |
| `name` | `str` | 发送者的名称 [src/agentscope/message/_base.py:78]()。 |
| `content` | `list[ContentBlock]` | 一组结构化块 [src/agentscope/message/_base.py:80]()。 |
| `role` | `Literal` | 取值为 `user`、`assistant` 或 `system` 之一 [src/agentscope/message/_base.py:82]()。 |
| `id` | `str` | 唯一的消息标识符，由 `_generate_id` 生成 [src/agentscope/message/_base.py:84]()。 |
| `usage` | `Usage \| None` | Token 消耗详情（输入/输出）[src/agentscope/message/_base.py:96]()。 |
| `metadata` | `dict` | 用于扩展的任意键值对 [src/agentscope/message/_base.py:92]()。 |
| `created_at` | `str` | 消息创建时间的 ISO 时间戳 [src/agentscope/message/_base.py:94]()。 |
| `finished_at` | `str \| None` | 消息的完成时间 [src/agentscope/message/_base.py:104]()。 |
| `finished_reason` | `ReplyFinishedReason \| None` | 回复的终止原因（例如 `COMPLETED`、`INTERRUPTED`、`EXCEED_MAX_ITERS`）[src/agentscope/message/_base.py:106-108]()。 |
| `structured_output` | `dict \| None` | 在请求且成功生成时的结构化输出 [src/agentscope/message/_base.py:109-114]()。 |
| `error` | `ErrorInfo \| None` | 当 `finished_reason` 为 `ERROR` 时的结构化错误信息 [src/agentscope/message/_base.py:115-117]()。 |

来源：[src/agentscope/message/_base.py:70-117]()

## 内容块类型

内容块类型定义了任意消息的构建单元 [src/agentscope/message/_block.py:11-184]()。

### 文本与推理块
- **TextBlock**：表示标准文本内容 [src/agentscope/message/_block.py:11-24]()。
- **ThinkingBlock**：捕获内部推理或 "思维链"。它通过 `ConfigDict(extra="allow")` 允许提供方特有的额外字段 [src/agentscope/message/_block.py:26-53]()。
- **HintBlock**：用于在推理-行动循环中向 LLM 提供指令或提示。当传递给 LLM API 时，hint 块会被转换为一条 user 消息 [src/agentscope/message/_block.py:101-126]()。

来源：[src/agentscope/message/_block.py:11-126]()

### 多模态数据块
`DataBlock` 处理图像、音频和视频等二进制内容 [src/agentscope/message/_block.py:83-99]()。它使用 `source` 字段：
- **URLSource**：一个合法的 URI 字符串及其 MIME `media_type` [src/agentscope/message/_block.py:67-81]()。
- **Base64Source**：内联的 base64 编码数据字符串及其 MIME `media_type` [src/agentscope/message/_block.py:56-65]()。

来源：[src/agentscope/message/_block.py:56-99]()

### 工具交互块
工具交互跟踪执行状态：
- **ToolCallBlock**：跟踪工具调用，字段包括 `id`、`name`、`input` 和 `state`（`ToolCallState`）[src/agentscope/message/_block.py:138-151]()。`state` 字段会依次经历 `PENDING`、`ASKING`、`ALLOWED`、`SUBMITTED` 和 `FINISHED` [src/agentscope/message/_block.py:151-175]()。
- **ToolResultBlock**：表示工具执行的结果，包含其 `output` 与 `state`（`ToolResultState`）[src/agentscope/message/_block.py:186-235]()。

来源：[src/agentscope/message/_block.py:138-235]()

## 数据流：从代码到协议

### 图：自然语言空间到消息与块实体

```mermaid
graph TB
    subgraph NaturalLanguageSpace
        UserPrompt["User Prompt Text"]
        ModelReasoning["Model Reasoning Text"]
        ToolCallRequest["Tool Call Request"]
        ToolResultOutput["Tool Result Output"]
    end

    subgraph CodeEntitySpace
        UserMsg["UserMsg (src/agentscope/message/_base.py)"]
        AssistantMsg["AssistantMsg (src/agentscope/message/_base.py)"]
        TextBlock["TextBlock (src/agentscope/message/_block.py)"]
        ThinkingBlock["ThinkingBlock (src/agentscope/message/_block.py)"]
        ToolCallBlock["ToolCallBlock (src/agentscope/message/_block.py)"]
        ToolResultBlock["ToolResultBlock (src/agentscope/message/_block.py)"]
        
        UserPrompt -->|"Becomes"| UserMsg
        UserMsg -->|"Contains"| TextBlock
        
        ModelReasoning -->|"Becomes"| ThinkingBlock
        ToolCallRequest -->|"Becomes"| ToolCallBlock
        ToolResultOutput -->|"Becomes"| ToolResultBlock

        AssistantMsg -->|"Can contain"| TextBlock
        AssistantMsg -->|"Can contain"| ThinkingBlock
        AssistantMsg -->|"Can contain"| ToolCallBlock
        AssistantMsg -->|"Can contain"| ToolResultBlock
    end
```
来源：[src/agentscope/message/_base.py:70-130]()、[src/agentscope/message/_block.py:11-235]()

### 图：多模态来源到 DataBlock 的映射

```mermaid
graph TB
    subgraph NaturalLanguageSpace
        LocalImage["Local Image File"]
        RemoteImage["Remote Image URL"]
        AudioClip["Audio Clip Data"]
    end

    subgraph CodeEntitySpace
        Base64Source["Base64Source (src/agentscope/message/_block.py)"]
        URLSource["URLSource (src/agentscope/message/_block.py)"]
        DataBlock["DataBlock (src/agentscope/message/_block.py)"]
        
        LocalImage -->|"Encoded as"| Base64Source
        RemoteImage -->|"Referenced by"| URLSource
        AudioClip -->|"Encoded as"| Base64Source
        
        Base64Source -->|"Used in"| DataBlock
        URLSource -->|"Used in"| DataBlock
    end
```
来源：[src/agentscope/message/_block.py:56-99]()

## 流式与事件累积

`Msg` 对象是响应式的。在流式执行期间，智能体会发出 `AgentEvent` 对象。`Msg.append_event(event)` 方法会实时变更消息状态 [src/agentscope/message/_base.py:211-224]()。该方法对于从细粒度事件流构建完整的 `Msg` 对象至关重要，如 `tests/event_to_message_test.py` 中所示 [tests/event_to_message_test.py:186-219]()。

来源：[src/agentscope/message/_base.py:211-224]()、[tests/event_to_message_test.py:186-219]()

### 图：经由事件流的消息生命周期

```mermaid
sequenceDiagram
    participant Agent as "Agent (src/agentscope/agent)"
    participant Msg as "Msg (src/agentscope/message/_base.py)"
    participant EventStream as "AgentEvent Stream (src/agentscope/event/_event.py)"
    
    Agent->>EventStream: "Emit ReplyStartEvent"
    EventStream->>Msg: "append_event(ReplyStartEvent)"
    Note over Msg: "Initializes Msg with reply_id, name, role"
    
    Agent->>EventStream: "Emit TextBlockStartEvent"
    EventStream->>Msg: "append_event(TextBlockStartEvent)"
    Note over Msg: "Adds new TextBlock to content"
    
    Agent->>EventStream: "Emit TextBlockDeltaEvent"
    EventStream->>Msg: "append_event(TextBlockDeltaEvent, delta='Hello')"
    Note over Msg: "Appends 'Hello' to TextBlock.text"
    
    Agent->>EventStream: "Emit ThinkingBlockStartEvent"
    EventStream->>Msg: "append_event(ThinkingBlockStartEvent)"
    Note over Msg: "Adds new ThinkingBlock to content"
    
    Agent->>EventStream: "Emit ThinkingBlockDeltaEvent"
    EventStream->>Msg: "append_event(ThinkingBlockDeltaEvent, delta='thinking...')"
    Note over Msg: "Appends 'thinking...' to ThinkingBlock.thinking"
    
    Agent->>EventStream: "Emit ToolCallStartEvent"
    EventStream->>Msg: "append_event(ToolCallStartEvent)"
    Note over Msg: "Adds new ToolCallBlock (state='pending')"
    
    Agent->>EventStream: "Emit ToolCallDeltaEvent"
    EventStream->>Msg: "append_event(ToolCallDeltaEvent, delta='{\"tool\":\"foo\"}')"
    Note over Msg: "Accumulates ToolCallBlock.input"
    
    Agent->>EventStream: "Emit RequireUserConfirmEvent"
    EventStream->>Msg: "append_event(RequireUserConfirmEvent)"
    Note over Msg: "Updates ToolCallBlock.state to 'asking'"
    
    Agent->>EventStream: "Emit UserConfirmResultEvent (approved)"
    EventStream->>Msg: "append_event(UserConfirmResultEvent)"
    Note over Msg: "Updates ToolCallBlock.state to 'allowed'"
    
    Agent->>EventStream: "Emit ToolResultStartEvent"
    EventStream->>Msg: "append_event(ToolResultStartEvent)"
    Note over Msg: "Adds new ToolResultBlock"
    
    Agent->>EventStream: "Emit ToolResultTextDeltaEvent"
    EventStream->>Msg: "append_event(ToolResultTextDeltaEvent, delta='Result text')"
    Note over Msg: "Appends to ToolResultBlock.output"
    
    Agent->>EventStream: "Emit ReplyEndEvent"
    EventStream->>Msg: "append_event(ReplyEndEvent)"
    Note over Msg: "Sets Msg.finished_at and Msg.finished_reason"
```
来源：[src/agentscope/message/_base.py:211-224]()、[src/agentscope/event/_event.py:25-68]()、[tests/event_to_message_test.py:186-219]()

### 关键的事件到块映射
- **TextBlockStartEvent**、**TextBlockDeltaEvent**、**TextBlockEndEvent**：管理 `TextBlock` 的生命周期与内容累积 [src/agentscope/event/_event.py:160-196]()。
- **ThinkingBlockStartEvent**、**ThinkingBlockDeltaEvent**、**ThinkingBlockEndEvent**：管理 `ThinkingBlock` 的生命周期与内容累积 [src/agentscope/event/_event.py:42-45]()。
- **DataBlockStartEvent**、**DataBlockDeltaEvent**、**DataBlockEndEvent**：管理 `DataBlock` 的生命周期与内容累积 [src/agentscope/event/_event.py:197-214]()。
- **ToolCallStartEvent**、**ToolCallDeltaEvent**、**ToolCallEndEvent**：管理 `ToolCallBlock` 的生命周期与输入累积 [src/agentscope/event/_event.py:48-51]()。
- **ToolResultStartEvent**、**ToolResultTextDeltaEvent**、**ToolResultDataDeltaEvent**、**ToolResultEndEvent**：管理 `ToolResultBlock` 的生命周期与输出累积（文本或数据）[src/agentscope/event/_event.py:52-56]()。
- **RequireUserConfirmEvent**：将 `ToolCallBlock` 的状态变为 `ASKING` [src/agentscope/event/_event.py:59]()。
- **UserConfirmResultEvent**：根据用户确认结果更新 `ToolCallBlock` 状态（例如 `ALLOWED` 或 `FINISHED`）[src/agentscope/event/_event.py:62]()。
- **RequireExternalExecutionEvent**：将 `ToolCallBlock` 的状态变为 `SUBMITTED` [src/agentscope/event/_event.py:60]()。
- **ExternalExecutionResultEvent**：直接向消息内容追加一个 `ToolResultBlock` [src/agentscope/event/_event.py:64]()。
- **ModelCallEndEvent**：更新 `Msg` 对象的 `usage` 字段 [src/agentscope/event/_event.py:138-157]()。
- **ReplyEndEvent**：为 `Msg` 设置 `finished_at` 时间戳与 `finished_reason` [src/agentscope/event/_event.py:111-125]()。

来源：[src/agentscope/event/_event.py:25-68]()、[src/agentscope/event/_event.py:111-214]()、[tests/event_to_message_test.py:30-63]()

## 辅助方法

`Msg` 类提供了用于访问和过滤内容的工具方法：
- `get_text_content(separator)`：将所有 `TextBlock` 内容拼接为单个字符串 [src/agentscope/message/_base.py:155-159]()。
- `get_content_blocks(block_type)`：返回与指定类型匹配的、经过过滤的块序列 [src/agentscope/message/_base.py:160-197]()。
- `has_content_blocks(block_type)`：检查消息是否包含给定类型的块 [src/agentscope/message/_base.py:131-154]()。

来源：[src/agentscope/message/_base.py:131-197]()

---

---

<!-- 2.5 -->
# 2.5 中间件系统
## 目的与范围

本页提供 AgentScope 2.0 中间件系统的完整技术文档。中间件架构提供了一套结构化的拦截机制，可在智能体的整个生命周期中修改、扩展并观察智能体行为，而无需改动核心类 [src/agentscope/middleware/_base.py:13-53]()。你将了解 `MiddlewareBase`、七个钩子点（`on_reply`、`on_reasoning`、`on_acting`、`on_model_call`、`on_system_prompt`、`on_check_permission` 和 `on_compress_context`）[src/agentscope/middleware/_base.py:16-28]()、洋葱与转换器两种执行模式 [src/agentscope/middleware/_base.py:19-28]()，以及诸如 `ReplyBudgetControlMiddleware` [src/agentscope/middleware/_budget.py:21-70]() 和 `ToolOffloadMiddleware` [src/agentscope/middleware/_base.py:124-168]() 的具体实现。

来源：[src/agentscope/middleware/_base.py:1-53]()、[src/agentscope/middleware/_budget.py:21-70]()

---

## MiddlewareBase 与钩子点

所有自定义与内置中间件都继承自 `MiddlewareBase` [src/agentscope/middleware/_base.py:13-66]()。基类定义了子类可以选择性重写的方法签名。运行时检查方法 `is_implemented()` 会检测子类中重写了哪些钩子方法，从而避免为未使用的钩子带来不必要的执行开销 [src/agentscope/middleware/_base.py:55-66]()。

系统提供七个执行钩子点，分为两种架构模式 [src/agentscope/middleware/_base.py:16-28]()：

| 钩子点 | 描述 | 模式 | 代码引用 |
|------------|-------------|---------|----------------|
| `on_reply` | 拦截整个回复循环，从输入消息到最终响应生成。允许吞掉完成事件，以强制进入后续推理轮次。 | 洋葱 | [src/agentscope/middleware/_base.py:68-95]() |
| `on_reasoning` | 在选定工具或触发模型生成之前，拦截推理/思考生成阶段。 | 洋葱 | [src/agentscope/middleware/_base.py:101-123]() |
| `on_acting` | 拦截单个工具的执行。**仅**包装纯 I/O 执行层（`toolkit.call_tool`），以确保卸载期间的状态安全。 | 洋葱 | [src/agentscope/middleware/_base.py:124-168]() |
| `on_check_permission` | 在 schema 校验之后、决策消费之前，拦截对某个工具调用的权限检查。 | 洋葱 | [src/agentscope/middleware/_base.py:170-179]() |
| `on_model_call` | 拦截原始模型 API 调用，可访问模型请求、响应或流式块。 | 洋葱 | [src/agentscope/middleware/_base.py:13-53]() |
| `on_compress_context`| 拦截由 token 阈值触发的上下文压缩例程。 | 洋葱 | [src/agentscope/middleware/_base.py:13-53]() |
| `on_system_prompt` | 顺序流水线，动态变换系统提示词字符串。 | 转换器 | [src/agentscope/middleware/_base.py:27-29]() |

来源：[src/agentscope/middleware/_base.py:13-233]()

---

## 架构模式：洋葱与转换器

中间件系统采用两种主要的组合模式：

### 1. 洋葱模式（异步装饰器）
对于 `on_reply`、`on_reasoning`、`on_acting`、`on_check_permission`、`on_model_call` 和 `on_compress_context` 等钩子，中间件以洋葱模式包装执行 [src/agentscope/middleware/_base.py:19-26]()。每个中间件都会收到一个 `next_handler` 可调用对象 [src/agentscope/middleware/_base.py:72]()，它调用该对象并从中 `yields`（或 await）。执行在预处理阶段由外向内流动，抵达核心方法，随后在事件或返回值被回传时由内向外流动。

### 2. 转换器模式（顺序流水线）
对于 `on_system_prompt`，中间件构成严格的顺序流水线，每个中间件依次修改系统提示词字符串，并将累积结果继续向前传递 [src/agentscope/middleware/_base.py:27-29]()。

### 图：中间件执行流与代码实体关联
```mermaid
sequenceDiagram
    participant Agent as "Agent.reply_stream()"
    participant OuterMW as "MiddlewareBase (Outer)"
    participant InnerMW as "MiddlewareBase (Inner)"
    participant Core as "Agent._reasoning_impl()"

    Agent->>OuterMW: "on_reasoning(agent, input_kwargs, next_handler)"
    activate OuterMW
    Note over OuterMW: "Pre-reasoning interception"
    OuterMW->>InnerMW: "next_handler()"
    activate InnerMW
    Note over InnerMW: "Pre-reasoning interception"
    InnerMW->>Core: "next_handler()"
    activate Core
    Core-->>InnerMW: "yield AgentEvent"
    deactivate Core
    InnerMW-->>OuterMW: "yield AgentEvent"
    deactivate InnerMW
    Note over OuterMW: "Post-reasoning processing"
    OuterMW-->>Agent: "yield AgentEvent"
    deactivate OuterMW
```
来源：[src/agentscope/middleware/_base.py:13-233]()

---

## 内置中间件

### ReplyBudgetControlMiddleware
`ReplyBudgetControlMiddleware` 为每次回复强制执行加权 token 预算 [src/agentscope/middleware/_budget.py:21-70]()。
*   **状态管理**：它跟踪一次回复内跨多次模型调用的累计 token 用量，并将状态存储在 `agent.state.middle_context` 中，以中间件 key 和 `reply_id` 为键 [src/agentscope/middleware/_budget.py:21-70]()。这确保了在 human-in-the-loop（HITL）中断后仍能保持状态。
*   **强制执行**：当加权成本超过 `token_budget` 时，中间件会向上下文注入一个 `HintBlock`，并将 `tool_choice` 覆盖为 `ToolChoice(mode="none")`，强制智能体收尾而不再调用其他工具 [src/agentscope/middleware/_budget.py:21-70]()。

来源：[src/agentscope/middleware/_budget.py:21-199]()

### ToolOffloadMiddleware
`ToolOffloadMiddleware` 在服务层架构中处理异步工具执行卸载。
*   **机制**：它拦截 `on_acting` [src/agentscope/middleware/_base.py:124-168]()，以判断某个工具调用是否应被卸载到后台任务管理器。
*   **安全边界**：由于 `on_acting` **仅**包装纯 I/O 执行层（`toolkit.call_tool`），它与权限检查和上下文变更完全解耦，从而使后台卸载免受竞态条件影响（注入状态的工具除外）[src/agentscope/middleware/_base.py:130-146]()。

来源：[src/agentscope/middleware/_base.py:124-168]()、[src/agentscope/middleware/_budget.py:21-70]()

---

## 中间件装配与生命周期接线

当 `Agent` 实例初始化时，它会处理传入的 `middlewares` 列表。借助 `is_implemented()` [src/agentscope/middleware/_base.py:55-66]()，它将每个中间件注册到专门的内部钩子队列中（例如 `_reply_middlewares`、`_reasoning_middlewares`、`_acting_middlewares`）。

### 图：类结构与组件关联
```mermaid
classDiagram
    class MiddlewareBase {
        +is_implemented(hook_name: str) bool
        +on_reply(agent, input_kwargs, next_handler) AsyncGenerator
        +on_reasoning(agent, input_kwargs, next_handler) AsyncGenerator
        +on_acting(agent, input_kwargs, next_handler) AsyncGenerator
        +on_model_call(agent, input_kwargs, next_handler) AsyncGenerator
        +on_system_prompt(agent, prompt: str) str
        +on_check_permission(agent, input_kwargs, next_handler) PermissionDecision
        +on_compress_context(agent, input_kwargs, next_handler) AsyncGenerator
    }

    class ReplyBudgetControlMiddleware {
        +token_budget: float
        +on_reply(agent, input_kwargs, next_handler)
        +on_reasoning(agent, input_kwargs, next_handler)
    }

    class ToolOffloadMiddleware {
        +on_acting(agent, input_kwargs, next_handler)
    }

    class Agent {
        -_reply_middlewares: list
        -_reasoning_middlewares: list
        -_acting_middlewares: list
        +reply_stream(inputs) AsyncGenerator
        -_reasoning_impl()
    }

    class AgentState {
        +middle_context: dict
        +session_id: str
    }

    MiddlewareBase <|-- ReplyBudgetControlMiddleware : "inherits"
    MiddlewareBase <|-- ToolOffloadMiddleware : "inherits"
    Agent "1" *-- "many" MiddlewareBase : "registers via is_implemented()"
    Agent "1" *-- "1" AgentState : "stores middleware state"
```
来源：[src/agentscope/middleware/_base.py:13-66]()、[src/agentscope/middleware/_budget.py:21-70]()

---

---

<!-- 2.6 -->
# 2.6 权限系统
## 目的与范围

AgentScope 2.0 中的权限系统为工具执行提供了细粒度的、基于规则的安全与策略强制执行层。它介于智能体生成的工具调用与其执行环境之间，确保智能体在与文件系统修改、shell 执行等敏感能力交互时的安全性与合规性 [src/agentscope/permission/_types.py:3-13]()。

**关键能力：**
- **动态策略执行**：在运行时依据工具名称和具体工具参数（例如文件路径、命令子串），通过 `PermissionEngine.check_permission()` 评估权限 [src/agentscope/permission/_engine.py:17-31]()。
- **安全护栏**：针对危险操作的内置防护（例如破坏性 shell 命令、编辑 `.bashrc` 等敏感文件、命令注入模式），即使在宽松模式下也依然生效，这由 `bypass_immune` 标志实现 [src/agentscope/permission/_decision.py:33-68]()。
- **人机协同（HITL）**：支持 `ASK` 行为，可中断智能体执行循环以请求用户显式确认 [src/agentscope/permission/_types.py:88-102]()。
- **运行模式**：可配置的执行策略（`PermissionMode`），涵盖从严格的 `DEFAULT` 到 `BYPASS` 以及 `EXPLORE`（只读）[src/agentscope/permission/_types.py:18-86]()。

来源：[src/agentscope/permission/_types.py:3-102]()、[src/agentscope/permission/_engine.py:17-31]()、[src/agentscope/permission/_decision.py:10-68]()

---

## 核心组件与数据结构

权限架构围绕若干核心类展开，它们分别负责持有规则、上下文、决策与评估逻辑。

### 权限实体

| 类 / 枚举 | 角色 | 关键属性 / 方法 |
| :--- | :--- | :--- |
| `PermissionRule` | 定义一个具体的权限规则匹配模式与行为。 | `tool_name`、`rule_content`、`behavior`、`source` [src/agentscope/permission/_engine.py:49-62]() |
| `PermissionContext` | 持有会话当前生效的运行时配置与规则集合。 | `mode`、`allow_rules`、`deny_rules`、`ask_rules`、`working_directories` [src/agentscope/permission/_engine.py:33-47]() |
| `PermissionDecision` | 表示一次评估的结果。 | `behavior`（ALLOW/DENY/ASK）、`message`、`suggested_rules`、`bypass_immune` [src/agentscope/permission/_decision.py:10-68]() |
| `PermissionEngine` | 编排策略评估与规则匹配。 | `check_permission()`、`add_rule()`、`_check_default()` [src/agentscope/permission/_engine.py:17-115]() |

### 权限模式（`PermissionMode`）

引擎行为由 `PermissionMode` 中定义的五个具体模式决定 [src/agentscope/permission/_types.py:18-86]()：

1.  **`DEFAULT`**：严格运行模式。除非匹配只读快速路径，否则每个操作都需要显式的 `ALLOW` 规则或通过工具安全检查 [src/agentscope/permission/_types.py:27-35]()。
2.  **`ACCEPT_EDITS`**：开发模式。当目标路径解析到已授权的工作目录内时，自动允许文件写入/读取和目录操作 [src/agentscope/permission/_types.py:37-42]()。
3.  **`EXPLORE`**：只读模式。允许标记为只读的工具（如 `Read`、`Grep`、`Glob`）和只读 bash 命令，但阻止任何修改 [src/agentscope/permission/_types.py:44-50]()。
4.  **`BYPASS`**：沙箱模式。绕过标准确认规则与安全检查，除非存在用户显式配置的 `DENY` 或 `ASK` 规则 [src/agentscope/permission/_types.py:52-59]()。
5.  **`DONT_ASK`**：无人值守模式。将所有 `ASK` 决策（包括安全 ASK）转换为 `DENY`，以便进行无头后台执行 [src/agentscope/permission/_types.py:61-63]()。

来源：[src/agentscope/permission/_types.py:18-86]()、[src/agentscope/permission/_engine.py:104-115]()、[src/agentscope/tool/_builtin/_bash.py:25-136]()

---

## 评估引擎与优先级架构

`PermissionEngine` 通过将请求分发给特定模式的内部处理器（例如 `_check_default()`、`_check_accept_edits()`）来协调权限检查 [src/agentscope/permission/_engine.py:104-115]()。

### 图：权限评估代码实体流程
```mermaid
graph TB
    Agent["Agent"] -->|calls| PermissionEngine["PermissionEngine.check_permission()"]
    PermissionEngine -->|dispatches| ModeHandler["PermissionEngine._check_default()"]
    
    ModeHandler -->|1. checks| DenyCheck["PermissionEngine._check_deny_rules()"]
    DenyCheck -->|matched| DenyDecision["PermissionDecision(DENY)"]
    
    ModeHandler -->|2. checks| AskCheck["PermissionEngine._check_ask_rules()"]
    AskCheck -->|matched| AskDecision["PermissionDecision(ASK)"]
    
    ModeHandler -->|3. checks| ReadOnlyCheck["PermissionEngine._check_read_only_fast_path()"]
    ReadOnlyCheck -->|matched| AllowDecision1["PermissionDecision(ALLOW)"]
    
    ModeHandler -->|4. invokes| ToolCheck["ToolBase.check_permissions()"]
    ToolCheck -->|sensitive path| SafetyAsk["PermissionDecision(ASK,bypass_immune=True)"]
    
    ModeHandler -->|5. checks| AllowCheck["PermissionEngine._check_allow_rules()"]
    AllowCheck -->|matched| AllowDecision2["PermissionDecision(ALLOW)"]
    
    ModeHandler -->|6. fallback| DefaultFallback["PermissionDecision(ASK)"]
```
来源：[src/agentscope/permission/_engine.py:77-176]()、[src/agentscope/permission/_decision.py:10-68]()

### 规则优先级顺序
在标准模式（如 `DEFAULT`）下评估权限时，执行会遵循严格的优先级顺序 [src/agentscope/permission/_engine.py:117-176]()：
1.  **`DENY` 规则**：最高优先级。若存在匹配的拒绝规则，执行会被立即阻止 [src/agentscope/permission/_engine.py:150-155]()。
2.  **`ASK` 规则**：提示用户确认，并附带建议规则 [src/agentscope/permission/_engine.py:157-166]()。
3.  **只读快速路径**：自动允许已知的只读工具与命令 [src/agentscope/permission/_engine.py:168-173]()。
4.  **`tool.check_permissions`**：工具特有的安全逻辑。若其返回 **bypass-immune**（免疫绕过）的 `ASK`（例如访问 `/etc/passwd` 或 `.bashrc` 等敏感路径），则不能被允许规则覆盖 [src/agentscope/permission/_engine.py:117-176]()。
5.  **`ALLOW` 规则**：若没有更高优先级的规则或安全护栏阻止，则授予权限 [src/agentscope/permission/_engine.py:77-115]()。
6.  **默认回退**：在 `DEFAULT` 模式下解析为 `ASK`，在 `DONT_ASK` 模式下解析为 `DENY` [src/agentscope/permission/_types.py:18-86]()。

来源：[src/agentscope/permission/_engine.py:117-176]()、[tests/permission_engine_test.py:30-130]()

---

## Bash 命令解析与只读分析

`Bash` 工具与权限引擎借助 `BashCommandParser`，使用 `tree-sitter-bash` 对 shell 命令进行精确的语法分析 [src/agentscope/tool/_builtin/_bash_parser.py:144-150]()。

### 图：Bash 命令解析实体流程
```mermaid
graph LR
    BashTool["Bash.check_permissions()"] -->|passes command| BashCommandParser["BashCommandParser.is_read_only_command()"]
    
    BashCommandParser -->|parses AST| TreeSitter["Parser(Language(tsbash.language()))"]
    TreeSitter -->|splits compound| SplitCmd["BashCommandParser.split_compound_command()"]
    
    SplitCmd -->|evaluates subcommands| SingleCheck["BashCommandParser._is_single_command_read_only()"]
    SingleCheck -->|checks| ReadOnlySet["READ_ONLY_COMMANDS / SAFE_COMMANDS"]
    
    ReadOnlySet -->|valid| ReturnTrue["Returns True (Read-Only)"]
    ReadOnlySet -->|mutating/unknown| ReturnFalse["Returns False (Requires Permission)"]
```
来源：[src/agentscope/tool/_builtin/_bash.py:25-136]()、[src/agentscope/tool/_builtin/_bash_parser.py:144-198]()

- **复合命令拆分**：包含 `&&`、`||`、`;` 或 `|` 的表达式会通过 AST 检查被分解为各个子命令，确保*每一个*子命令都是只读的，整个复合命令才符合只读快速路径的条件 [src/agentscope/tool/_builtin/_bash_parser.py:151-194]()。
- **前缀匹配**：`match_rule()` 支持针对 shell 命令的前缀与通配符模式匹配（例如 `git:*`）[src/agentscope/tool/_builtin/_bash.py:25-136]()。
- **安全环境变量**：解析器在提取命令前缀时会识别并忽略安全的环境变量赋值（例如 `NODE_ENV=prod`），防止它们干扰规则匹配 [src/agentscope/tool/_builtin/_bash_parser.py:38-63]()。
- **危险节点类型**：解析器可以识别 AST 中的危险节点类型，例如命令替换或进程替换，这些用于检测潜在恶意命令 [src/agentscope/tool/_builtin/_bash_parser.py:21-21]()。

来源：[src/agentscope/tool/_builtin/_bash.py:25-136]()、[src/agentscope/tool/_builtin/_bash_parser.py:21-154]()、[src/agentscope/tool/_builtin/_bash_parser.py:38-63]()、[tests/permission_bash_parser_test.py:53-79]()

---

## 工具特有权限集成

内置工具通过重写 `check_permissions()`、`match_rule()` 及相关钩子来实现自定义安全策略 [src/agentscope/tool/_builtin/_bash.py:25-136]()。

- **危险路径检查**：文件工具（`Write`、`Edit`、`Read`）会针对敏感文件与目录校验路径，以触发 bypass-immune 的 `ASK` 决策 [src/agentscope/tool/_builtin/_bash.py:10-12]()。
- **工作目录集成**：在 `ACCEPT_EDITS` 模式下，若目标路径位于已授权的工作目录内，文件和文件系统操作会自动放行 [src/agentscope/permission/_types.py:37-42]()。
- **Write 工具预读要求**：`Write` 工具强制要求现有文件必须已在当前对话中被智能体读取过，才能被覆盖，以防止意外的数据丢失 [tests/builtin_bash_test.py:1-190]()。

来源：[src/agentscope/tool/_builtin/_bash.py:25-136]()、[src/agentscope/permission/_types.py:37-42]()、[tests/builtin_bash_test.py:1-190]()

---

## 使用示例

配置带有自定义规则的 `PermissionEngine` 实例并执行检查：

```python
from agentscope.permission import (
    PermissionEngine, 
    PermissionContext, 
    PermissionRule, 
    PermissionMode, 
    PermissionBehavior
)
from agentscope.tool import Bash

# 1. Setup Context with an ALLOW rule for git commands
context = PermissionContext(
    mode=PermissionMode.DEFAULT,
)
engine = PermissionEngine(context)
engine.add_rule(PermissionRule(
    tool_name="Bash",
    rule_content="git:*",
    behavior=PermissionBehavior.ALLOW,
    source="user"
))

# 2. Check permission for an allowed command
decision = await engine.check_permission(Bash(), {"command": "git status"})

# 3. Check permission for an unhandled command (returns ASK)
decision = await engine.check_permission(Bash(), {"command": "rm -rf tmp/"})
```

来源：[src/agentscope/permission/_engine.py:33-75]()、[tests/permission_engine_test.py:1-100]()

---

---

<!-- 2.7 -->
# 2.7 流水线、SOP 引擎与 A2A 智能体
本页记录 AgentScope 的固定逻辑工作流与互操作层：流水线抽象（`PipelineProtocol`）、`GoalPipeline`（执行器/验证器循环）、`TeamPipeline`（领导者-工作者多智能体委派）、SOP 子系统（`SOP`/`SOPStep` 定义、`SOPEngine`、`SOPRunState`/`SOPPhase`），以及用于 Agent-to-Agent 协议互操作的 `A2AAgent`/`A2AAgentState`。

---

## 1. 流水线抽象与协议

AgentScope 的流水线围绕智能体提供确定性的、多层次的编排。为确保无缝的可替换性，流水线的各种实现遵循 `PipelineProtocol`，并与独立的 `Agent` 类的核心接口（`reply_stream()`、`reply()` 和 `observe()`）保持一致。

`PipelineProtocol` 定义了结构化契约，使任何复合多智能体工作流都能直接接入控制台、路由器以及更高层的执行循环，而无需改动客户端代码。

### 自然语言到代码实体空间：流水线编排
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserQueryInputMsg["UserQueryInputMessage"] --> PipelineExecutionController["PipelineExecutionController"]
        PipelineExecutionController --> ExecutorAgentStep["ExecutorAgentWorkingStep"]
        ExecutorAgentStep --> VerifierAgentEvaluation["VerifierAgentEvaluation"]
        VerifierAgentEvaluation --> UnifiedEventStreamOutput["UnifiedEventStreamOutput"]
    end
    subgraph "CodeEntitySpace"
        UserMsg["UserMsg"] --> PipelineProtocol["PipelineProtocol"]
        PipelineProtocol --> GoalPipeline["GoalPipeline"]
        GoalPipeline --> Agent["Agent"]
        GoalPipeline --> AgentEvent["AgentEvent"]
    end
```
*图 1：流水线编排的自然语言到代码实体空间映射。*

来源：`[src/agentscope/pipeline/_base.py:1-32]()`、`[src/agentscope/pipeline/_goal_pipeline.py:1-60]()`

---

## 2. GoalPipeline 与验证循环

`GoalPipeline` 实现了一种迭代式的执行器-验证器模式。它驱动执行智能体朝着目标推进，同时将输出经由验证智能体进行路由，并安全地管理重试、迭代上限以及人机协同（HITL）暂停状态 `[src/agentscope/pipeline/_goal_pipeline.py:55-90]()`。

### 执行器-验证器架构
该流水线协调两个主要角色：
1. **执行器（Executor）**：生成内容、调用工具或求解子任务。
2. **验证器（Verifier）**：对照既定目标评估执行器的输出，返回结构化报告。

内部循环依赖与流水线一同定义的两个私有 schema 类：
- `_ExecutionReport`：捕获执行器步骤的输出产物、工具状态和状态标志 `[src/agentscope/pipeline/_goal_pipeline.py:22-31]()`。
- `_VerificationResult`：持有验证器返回的评估结果、错误描述以及通过/失败布尔标志 `[src/agentscope/pipeline/_goal_pipeline.py:34-52]()`。

### 迭代控制与 HITL 安全性
`GoalPipeline` 接受配置参数 `max_iters` 与 `max_retries`，以防止在顽固的推理路径中陷入无限循环 `[src/agentscope/pipeline/_goal_pipeline.py:59-90]()`。迭代跟踪是状态感知且 HITL 安全的：若某个执行或验证步骤因等待用户确认（`RequireUserConfirmEvent`）而暂停，迭代计数会在恢复的轮次之间正确地挂起，从而避免过早的超时错误 `[src/agentscope/pipeline/_goal_pipeline.py:93-170]()`。

### GoalPipeline 执行循环
```mermaid
graph TD
    GoalPipelineReplyStream["GoalPipeline.reply_stream()"] --> RunExecutorAgent["Run Executor Agent"]
    RunExecutorAgent --> RunVerifierAgent["Run Verifier Agent"]
    RunVerifierAgent --> IsVerifiedSuccessfully["Is Verified Successfully?"]
    IsVerifiedSuccessfully -->|"No (Retry Budget Left)"| IncrementCounter["Increment Iteration / Retry Counter"]
    IncrementCounter --> RunExecutorAgent
    IsVerifiedSuccessfully -->|"No (Budget Exhausted)"| EmitErrorState["Emit Error / Fail State"]
    IsVerifiedSuccessfully -->|"Yes"| CompletePipelineReply["Complete Pipeline Reply"]
```
*图 2：GoalPipeline 执行-验证迭代控制循环。*

来源：`[src/agentscope/pipeline/_goal_pipeline.py:22-189]()`

---

## 3. TeamPipeline 与多智能体委派

`TeamPipeline` 实现了领导者-工作者委派模型，其中领导者智能体通过动态工具调用将任务分配给专门化的团队成员 `[src/agentscope/pipeline/_team_pipeline.py:110-128]()`。

### 团队结构（`TeamMember`、`_TeamAssign`）
- `TeamMember`：将一个底层 `Agent` 与一段描述性字符串关联起来，该字符串定义其专长以及应在何时被调用 `[src/agentscope/pipeline/_team_pipeline.py:37-49]()`。
- `_TeamAssign`：暴露给领导者的一个内部外部工具。其输入 schema 会动态枚举已注册的团队成员，并期望一个 `member` 名称与一个 `prompt` 字符串 `[src/agentscope/pipeline/_team_pipeline.py:51-100]()`。

### 执行与并发模型
当领导者调用 `TeamAssign` 时，流水线会在其自身隔离的上下文中执行目标成员智能体。成员的中间步骤对领导者保持隐藏；仅其最终回复作为工具结果返回。同一轮次中分配的成员会并发执行，但针对同一成员的多个分配会按调用顺序串行执行 `[src/agentscope/pipeline/_team_pipeline.py:110-186]()`。

来源：`[src/agentscope/pipeline/_team_pipeline.py:37-186]()`

---

## 4. SOP 子系统与 SOPEngine

标准作业流程（SOP）子系统提供了一种确定性机制，用于执行固定的里程碑或步骤序列（`SOPStep`），其中每个步骤都强制执行既定目标、执行规则与验证循环 `[src/agentscope/sop/_schema.py:1-204]()`、`[src/agentscope/sop/_engine.py:24-30]()`。

### SOP 定义（`SOP`、`SOPStep`、`SOPStepBase`）
- `SOP`：持有一组 `SOPStep` 实例、一个名称和一个描述 `[src/agentscope/sop/_schema.py:1-25]()`。
- `SOPStepBase` / `SOPStep`：定义一个里程碑，包含 `subject`、`description` 和 `max_attempts`。在标准 `SOPStep` 中，由执行器智能体完成工作，并由可选的验证器智能体依据结构化标准评估结果 `[src/agentscope/sop/_schema.py:65-204]()`。

### 执行引擎（`SOPEngine`）
`SOPEngine` 顺序遍历各个步骤。它管理运行状态（`SOPRunState`）、转换执行阶段（`SOPPhase`）、通过交接块（`_handover`）处理相邻步骤之间的交接，并在中断或 HITL 事件之间保留进度 `[src/agentscope/sop/_engine.py:24-174]()`。

### 自然语言到代码实体空间：SOP 子系统
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserTaskInputMsg["UserTaskInputMessage"] --> SOPEngineRunner["SOPEngineRunner"]
        SOPEngineRunner --> SOPStepExecutionPhase["SOPStepExecutionPhase"]
        SOPStepExecutionPhase --> StepHandoverPayload["StepHandoverPayload"]
        StepHandoverPayload --> NextSOPStepExecution["NextSOPStepExecution"]
    end
    subgraph "CodeEntitySpace"
        UserMsg["UserMsg"] --> SOPEngine["SOPEngine"]
        SOPEngine --> SOPStep["SOPStep"]
        SOPStep --> AgentLike["AgentLike"]
        SOPStep --> SOPRunState["SOPRunState"]
    end
```
*图 3：SOP 执行子系统的自然语言到代码实体空间映射。*

来源：`[src/agentscope/sop/_schema.py:1-204]()`、`[src/agentscope/sop/_engine.py:24-174]()`

---

## 5. Agent-to-Agent（A2A）协议互操作

`A2AAgent` 与 `A2AAgentState` 提供了实现 A2A 1.0 规范的有状态客户端适配器。这使本地 AgentScope 应用能够与远程的、兼容 A2A 的智能体服务器无缝交互 `[src/agentscope/agent/_a2a_agent.py:189-207]()`、`[src/agentscope/state/_a2a_state.py:1-23]()`。

### `A2AAgent` 与内容流映射
`A2AAgent` 有意避免继承基类 `Agent`。本地 `Agent` 管理自己的模型、工具包、工作区和提示词循环，而 `A2AAgent` 将推理委托给远程服务器。它仅在 `A2AAgentState` 中跟踪会话上下文（`context_id`）和任务延续标记（`task_id`）`[src/agentscope/agent/_a2a_agent.py:189-207]()`、`[src/agentscope/state/_a2a_state.py:1-23]()`。

当来自远程 A2A 服务器的响应块到达时，`A2AAgent` 通过 `_parts_to_events()` 将传入的 parts 映射为原生 AgentScope 事件流：
- 文本 parts 流入 `TextBlockStartEvent`、`TextBlockDeltaEvent` 和 `TextBlockEndEvent`（映射到 `TextBlock`）`[src/agentscope/agent/_a2a_agent.py:53-106]()`。
- 原始二进制与 URL parts 映射到 `DataBlockStartEvent`、`DataBlockDeltaEvent` 和 `DataBlockEndEvent`（映射到 `DataBlock`）`[src/agentscope/agent/_a2a_agent.py:108-149]()`。

### 自然语言到代码实体空间：A2A 互操作
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        ClientInputQuery["ClientInputQuery"] --> A2AAgentClientAdapter["A2AAgentClientAdapter"]
        A2AAgentClientAdapter --> A2ATransport["A2ATransport"]
        A2ATransport --> RemoteAgentScopeExecutorServer["RemoteAgentScopeExecutorServer"]
        RemoteAgentScopeExecutorServer --> DashScopeChatModel["DashScopeChatModel"]
    end
    subgraph "CodeEntitySpace"
        UserMsg["UserMsg"] --> A2AAgent["A2AAgent"]
        A2AAgent --> SdkClient["Client"]
        SdkClient --> AgentScopeExecutor["AgentScopeExecutor"]
        AgentScopeExecutor --> Agent["Agent"]
    end
```
*图 4：A2A 远程互操作的自然语言到代码实体空间映射。*

来源：`[src/agentscope/agent/_a2a_agent.py:40-207]()`、`[src/agentscope/state/_a2a_state.py:1-23]()`

---

---

<!-- 3 -->
# 3 模型集成
## 目的与范围

本文介绍 AgentScope 的模型集成层，它提供了与多个大语言模型（LLM）提供方、嵌入模型、文本转语音服务、分类器、语音识别（ASR）以及动态路由机制交互的统一接口。该集成层抽象掉各提供方特有的 API 差异，同时暴露工具调用、流式传输、结构化输出和多模态内容等通用能力。

关于智能体如何使用这些模型，请参阅[智能体系统](#2)。关于消息格式化和内容块的详细信息，请参阅[消息协议与内容块](#2.4)。关于模型与工具的集成，请参阅[工具系统](#4)。

来源：[src/agentscope/model/_base.py:37-38]()、[src/agentscope/credential/_factory.py:19-48]()

## 架构概览

AgentScope 实现了提供方抽象模式，所有 LLM 集成都继承自 `ChatModelBase` [src/agentscope/model/_base.py:37-38]() 并实现统一接口。每个提供方自行处理 API 通信、响应解析和功能映射，同时通过 `CredentialBase` [src/agentscope/model/_base.py:44-45]() 和格式化器 [src/agentscope/formatter/__init__.py:1-68]() 向智能体呈现一致的接口。

### 核心模型层次结构

下图将模型提供方的自然语言概念与其在 `agentscope.model` 中对应的代码实体联系起来。

标题："Model Integration Class Hierarchy"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        NLP["DashScopeProvider" / "OpenAIProvider" / "GeminiProvider"]
    end

    subgraph "CodeEntitySpace"
        A["ChatModelBase"] --> B["src/agentscope/model/_base.py"]
        C["CredentialBase"] --> D["src/agentscope/credential/_base.py"]
        E["CredentialFactory"] --> F["src/agentscope/credential/_factory.py"]
        
        G["DashScopeChatModel"] --> H["src/agentscope/model/_dashscope.py"]
        I["OpenAIChatModel"] --> J["src/agentscope/model/_openai_chat.py"]
        K["GeminiChatModel"] --> L["src/agentscope/model/_gemini.py"]
        M["AnthropicChatModel"] --> N["src/agentscope/model/_anthropic.py"]
        O["OllamaChatModel"] --> P["src/agentscope/model/_ollama.py"]
        Q["DeepSeekChatModel"] --> R["src/agentscope/model/_deepseek.py"]
        S["XAIChatModel"] --> T["src/agentscope/model/_xai.py"]
        U["MoonshotChatModel"] --> V["src/agentscope/model/_moonshot.py"]
        W["VolcengineChatModel"] --> X["src/agentscope/model/_volcengine.py"]
        MM["MiniMaxChatModel"] --> MN["src/agentscope/model/_minimax.py"]
    end
    
    NLP -.-> G
    NLP -.-> I
    NLP -.-> K
    
    A --> G
    A --> I
    A --> K
    A --> M
    A --> O
    A --> Q
    A --> S
    A --> U
    A --> W
    A --> MM
```

来源：[src/agentscope/model/_base.py:37-38]()、[src/agentscope/credential/_factory.py:19-48]()、[src/agentscope/model/__init__.py:8-18]()

### ChatModelBase 与提供方架构

`ChatModelBase` 接口 [src/agentscope/model/_base.py:37-38]() 定义了所有对话模型的契约。关键模式包括用于执行请求的 `__call__` / `_call_api` [src/agentscope/model/_base.py:182-199]()、响应解析，以及用于将 AgentScope 工具模式映射为各提供方特定载荷的工具格式化。它还通过 `_get_retryable_exceptions` [src/agentscope/model/_base.py:101-109]() 管理重试逻辑，并支持通过模型卡 YAML 系统列出模型 [src/agentscope/model/_base.py:135-180]()。

详细信息请参阅 [ChatModelBase 与提供方架构](#3.1)。

来源：[src/agentscope/model/_base.py:37-180]()

## 提供方实现

### DashScope 集成

`DashScopeChatModel` 类提供与阿里巴巴 DashScope API 的集成，支持多模态、思考参数（`thinking_enable`、`thinking_budget`）以及使用 OpenAI 兼容客户端等高级功能 [src/agentscope/model/_dashscope.py:34-112]()。

详细信息请参阅 [DashScope 集成](#3.2)。

来源：[src/agentscope/model/_dashscope.py:34-112]()

### OpenAI 与兼容 API

该集成涵盖标准 OpenAI 模型以及 DeepSeek、XAI、Moonshot、火山引擎方舟（Volcengine Ark）和 MiniMax 等兼容提供方 [src/agentscope/model/__init__.py:13-18]()。

- **OpenAIChatModel 与 OpenAIResponseModel**：支持标准对话补全以及推理模型（o1、o3）[src/agentscope/model/_openai_chat.py:35-35]()、[src/agentscope/model/_openai_response.py:25-35]()。
- **DeepSeekChatModel**：专门针对 DeepSeek 的推理轨迹（`reasoning_content`）[src/agentscope/model/_deepseek.py:26-77]()。
- **MoonshotChatModel 与 VolcengineChatModel**：集成 Moonshot AI（Kimi）和火山引擎方舟（Doubao）模型，支持思考模式 [src/agentscope/model/_moonshot.py:26-75]()、[src/agentscope/model/_volcengine.py:25-80]()。
- **MiniMaxChatModel**：通过 MiniMax 的 Anthropic 兼容 API 集成 MiniMax M 系列模型，支持思考参数和多模态输入 [src/agentscope/model/_minimax.py:26-75]()、[src/agentscope/credential/_minimax.py:17-42]()、[scripts/model_examples/minimax_call.py:34-45]()、[scripts/model_examples/minimax_multiagent_multimodal.py:29-38]()。

详细信息请参阅 [OpenAI 与兼容 API](#3.3)。

来源：[src/agentscope/model/_openai_chat.py:35-108]()、[src/agentscope/model/_deepseek.py:26-77]()、[src/agentscope/model/_moonshot.py:26-75]()、[src/agentscope/model/_minimax.py:26-75]()、[src/agentscope/credential/_minimax.py:17-42]()、[scripts/model_examples/minimax_call.py:34-45]()、[scripts/model_examples/minimax_multiagent_multimodal.py:29-38]()

### Gemini、Anthropic 与 Ollama

- **GeminiChatModel**：处理 Gemini API 复杂的 JSON schema 清理和思考部分 [src/agentscope/model/_gemini.py:33-140]()。
- **AnthropicChatModel**：管理基于事件的流式传输和扩展思考模式 [src/agentscope/model/_anthropic.py:27-96]()。
- **OllamaChatModel**：提供本地模型集成，支持 `deepseek-r1` 等思考模型 [src/agentscope/model/_ollama.py:25-53]()。

详细信息请参阅 [Gemini 与 Anthropic 集成](#3.4)。

来源：[src/agentscope/model/_gemini.py:33-140]()、[src/agentscope/model/_anthropic.py:27-96]()、[src/agentscope/model/_ollama.py:25-53]()

## 消息格式化器

`FormatterBase` 架构负责将 AgentScope 的消息历史转换为各提供方所需的特定载荷格式 [src/agentscope/formatter/_formatter_base.py:1-25]()。

| 格式化器类 | 用途 | 源文件 |
|-----------------|---------|-------------|
| `ChatFormatter` | 标准的单智能体对话格式化。 | `src/agentscope/formatter/_formatter_base.py` |
| `MultiAgentFormatter` | 使用共享转录处理多智能体历史展平。 | `src/agentscope/formatter/_formatter_base.py` |
| `TruncatedFormatterBase` | 支持上下文窗口截断的格式化器基类。 | `src/agentscope/formatter/_formatter_base.py` |

`agentscope.formatter` 包包含特定于提供方的实现，例如 `DashScopeChatFormatter`、`OpenAIChatFormatter`、`AnthropicChatFormatter`、`GeminiChatFormatter`、`OllamaChatFormatter`、`DeepSeekChatFormatter`、`OpenAIResponseFormatter`、`MiniMaxChatFormatter`、`MoonshotChatFormatter`、`XAIChatFormatter` 和 `VolcengineChatFormatter`，每个实现都有对应的 `MultiAgentFormatter` 变体 [src/agentscope/formatter/__init__.py:5-48]()。

详细信息请参阅[消息格式化器](#3.5)。

来源：[src/agentscope/formatter/__init__.py:1-68]()

## 响应与消息结构

### ChatResponse 与内容块

所有模型提供方都以统一的 `ChatResponse` 格式返回响应 [src/agentscope/model/_model_response.py:14-14]()。在流式传输期间，`_StreamAccumulator` [src/agentscope/model/_utils.py:199-204]() 将增量收集到结构化内容块中，例如 `TextBlock`、`ThinkingBlock`、`ToolCallBlock` 和 `DataBlock` [src/agentscope/model/_base.py:23-30]()。

下图将自然语言响应类型与其具体代码实体类对应起来。

标题："Model Response Block Association"
```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        NL_RESP["ChatResponse" / "StreamingAccumulator"]
    end

    subgraph "CodeEntitySpace"
        CR["ChatResponse"] --> C1["src/agentscope/model/_model_response.py"]
        TB["TextBlock"] --> B1["src/agentscope/message/_text_block.py"]
        TH["ThinkingBlock"] --> B2["src/agentscope/message/_thinking_block.py"]
        TC["ToolCallBlock"] --> B3["src/agentscope/message/_tool_call_block.py"]
        DB["DataBlock"] --> B4["src/agentscope/message/_data_block.py"]
    end
    
    NL_RESP -.-> CR
    CR -- "contains list of" --> TB
    CR -- "contains list of" --> TH
    CR -- "contains list of" --> TC
    CR -- "contains list of" --> DB
```

来源：[src/agentscope/model/_model_response.py:14-14]()、[src/agentscope/model/_utils.py:199-204]()、[src/agentscope/model/_base.py:23-30]()

### 流式传输、结构化输出与工具调用

AgentScope 在各提供方之间支持高级模型功能：
- **流式执行**：通过 `_StreamAccumulator` 累积分块，同时转发增量 [src/agentscope/model/_utils.py:199-204]()。
- **结构化输出**：依据 Pydantic 模型验证输出，并自动生成 schema 和处理错误 [src/agentscope/model/_base.py:123-132]()。`_get_structured_output_fallback_exceptions` 方法 [src/agentscope/model/_base.py:123-132]() 允许提供方声明会触发结构化输出回退策略的异常 [tests/model_base_test.py:53-57]()。
- **工具调用**：可通过 `ToolChoice` 模式（`auto`、`none`、`required`）配置，并自动修复 JSON 参数 [src/agentscope/model/_base.py:31-33]()。

详细信息请参阅[流式传输、结构化输出与工具调用](#3.6)。

来源：[src/agentscope/model/_base.py:31-204]()、[tests/model_base_test.py:53-57]()

## 嵌入、TTS、分类器、路由与 ASR

除核心对话补全外，AgentScope 还提供用于嵌入、语音合成、分类、语音识别和运行时模型选择的集成子系统：

- **嵌入模型**：`EmbeddingModelBase` 为跨提供方的文本和多模态内容提供向量表示，并支持缓存和 RAG。详细信息请参阅[嵌入模型](#3.7)。
- **文本转语音（TTS）模型**：`TTSModelBase` 和 `TTSMiddleware` 将语音合成（DashScope/CosyVoice、OpenAI、Gemini）集成到智能体流水线中。详细信息请参阅[文本转语音（TTS）模型](#3.8)。
- **分类器模型**：`agentscope.classifier` 包定义了 `ClassifierModelBase`、问题类型（`BinaryQuestion`、`ChoiceQuestion`、`ScoreQuestion`、`BinaryCriteria`）以及 `JevClassifierModel` 等实现。详细信息请参阅[分类器模型](#3.9)。
- **模型路由**：`ModelRouterMiddleware` 和 `ChatModelCandidate` 支持按请求动态选择模型、回退链以及应用层模型服务。详细信息请参阅[模型路由](#3.10)。
- **语音识别（ASR）模型**：`agentscope.asr` 包定义了 `ASRModelBase`、`ASRResponse` 以及转录模型集成。详细信息请参阅[语音识别（ASR）模型](#3.11)。

来源：[src/agentscope/model/_base.py:37-38]()

---

---

<!-- 3.1 -->
# 3.1 ChatModelBase 与提供方架构
## 目的与范围

本页介绍支撑 AgentScope 2.0 中 LLM 集成的基础抽象类和实用工具。具体而言，它涵盖：
- `ChatModelBase` 抽象基类及其执行生命周期 [src/agentscope/model/_base.py:37-98]()。
- 方法模式（`_call_api`、`_parse_stream_response`、`_parse_completion_response`、`_format_tools`）。
- 标准化数据容器（`ChatResponse`、`ChatUsage` 和累积工具）[src/agentscope/model/_base.py:14-16]()、[src/agentscope/model/_utils.py:199-204]()。
- 通过 `CredentialBase` [src/agentscope/credential/_base.py:18-30]() 进行身份验证，以及 `OpenAICredential` [src/agentscope/credential/_openai.py:17-30]() 等具体凭据。
- 去中心化的模型卡 YAML 配置系统与发现机制 [src/agentscope/model/_base.py:135-180]()。

来源：[src/agentscope/model/_base.py:37-98]()、[src/agentscope/model/_base.py:135-180]()、[src/agentscope/model/_utils.py:199-204]()、[src/agentscope/credential/_base.py:18-30]()、[src/agentscope/credential/_openai.py:17-30]()

## 概览

模型集成层采用解耦架构，将模型执行逻辑、网络配置、API 身份验证和静态元数据分离：

1. **`ChatModelBase`**：定义核心执行模式（`__call__`、`_call_api`、`_call_api_with_structured_output`）的抽象基类 [src/agentscope/model/_base.py:37-38]()。
2. **`CredentialBase`**：管理 API 密钥、组织 ID 和提供方基础 URL 的基类 [src/agentscope/credential/_base.py:18-30]()、[src/agentscope/credential/_openai.py:17-30]()。
3. **`ModelCard`**：由 YAML 驱动的系统，用于定义模型能力、上下文窗口限制和默认参数 [src/agentscope/model/_base.py:135-180]()。
4. **提供方类**：将框架桥接到特定 REST 或 SDK 端点的具体实现（`OpenAIChatModel`、`DashScopeChatModel`）[src/agentscope/model/_openai_chat/_model.py:38-39]()。

### 类层次结构与空间映射

```mermaid
---
title: "ChatModel and Credential Class Hierarchy"
---
graph TD
    subgraph "NaturalLanguageSpace"
    A1["LLMCapabilitiesAndPrompts"]
    A2["APIAuthenticationAndSecrets"]
    end

    subgraph "CodeEntitySpace"
    B1["ChatModelBase"]
    B2["OpenAIChatModel"]
    B3["CredentialBase"]
    B4["OpenAICredential"]
    B5["ModelCard"]
    end

    A1 -->|ManagedBy| B5
    A2 -->|AuthenticatedBy| B3
    B1 -->|ExtendedBy| B2
    B3 -->|ExtendedBy| B4
    B3 -->|Instantiates| B1
    B5 -->|LoadedBy| B1
```
来源：[src/agentscope/model/_base.py:37-38]()、[src/agentscope/model/_openai_chat/_model.py:38-39]()、[src/agentscope/credential/_base.py:18-30]()、[src/agentscope/credential/_openai.py:17-30]()、[src/agentscope/model/_base.py:135-180]()

## ChatModelBase 接口与执行模式

`ChatModelBase` 类定义了所有提供方实现的契约。它管理重试、异常处理以及 API 调用的高层编排 [src/agentscope/model/_base.py:62-71]()、[src/agentscope/model/_base.py:184-198]()。

### 核心模式：`__call__` 与子类钩子

推理的入口点是 `__call__` 方法，它基于 `max_retries` 和 `retry_delay` 实现标准重试循环 [src/agentscope/model/_base.py:62-71]()、[src/agentscope/model/_base.py:184-198]()。它将实际的网络请求委托给提供方的 `_call_api` 实现。

子类实现一致的内部约定，将网络 I/O 与载荷转换解耦：
- `_format_tools(tools)`：将 AgentScope 的统一工具定义转换为提供方期望的 schema 格式。
- `_call_api(...)`：执行原始 HTTP 或基于 SDK 的客户端请求，返回完整响应或流式增量的异步生成器 [src/agentscope/model/_base.py:184-198]()。
- `_parse_stream_response(...)`：将原始流式分块转换为 AgentScope 标准化的增量结构。
- `_parse_completion_response(...)`：将非流式补全载荷转换为 `ChatResponse` 对象。

如果调用被取消（例如通过 `asyncio.CancelledError`），基类会拦截该取消并返回带有 `FinishedReason.INTERRUPTED` 的 `ChatResponse` [tests/model_base_test.py:171-187]()。对于流式调用，它使用 `_StreamAccumulator` 将增量收集为最终完整响应 [src/agentscope/model/_base.py:14-16]()、[src/agentscope/model/_utils.py:199-204]()。

| 方法 | 作用 | 返回类型 |
| :--- | :--- | :--- |
| `__call__` | 带重试逻辑的公共入口点 [src/agentscope/model/_base.py:184-198]() | `ChatResponse \| AsyncGenerator` |
| `_call_api` | 用于提供方特定 API 调用的抽象方法 [src/agentscope/model/_base.py:184-198]() | `ChatResponse \| AsyncGenerator` |
| `_get_retryable_exceptions` | 声明提供方特定的可重试错误类型 [src/agentscope/model/_base.py:101-110]() | `tuple[Type[Exception], ...]` |
| `_get_disable_thinking_kwargs` | 返回用于关闭推理/思考的提供方 kwargs [src/agentscope/model/_base.py:111-120]() | `dict` |
| `list_models` | 从本地 YAML 模型卡中发现模型 [src/agentscope/model/_base.py:135-180]() | `list[ModelCard]` |

来源：[src/agentscope/model/_base.py:62-198]()、[tests/model_base_test.py:171-187]()

## 模型响应、用量与累积

所有模型都返回标准化对象，以确保框架内的互操作性。

### ChatResponse、ChatUsage 与空间映射
`ChatResponse` 包含一系列内容块，体现现代 LLM 的多模态和智能体特性 [src/agentscope/model/_base.py:14-16]()。

```mermaid
---
title: "ChatResponse Content Blocks Mapping"
---
graph LR
    subgraph "NaturalLanguageSpace"
    N1["ModelGeneratedText"]
    N2["ChainOfThoughtReasoning"]
    N3["FunctionArguments"]
    N4["MultimodalAudioOrImage"]
    end

    subgraph "CodeEntitySpace"
    C1["TextBlock"]
    C2["ThinkingBlock"]
    C3["ToolCallBlock"]
    C4["DataBlock"]
    C5["ChatResponse"]
    C6["ChatUsage"]
    end

    N1 -->|MappedTo| C1
    N2 -->|MappedTo| C2
    N3 -->|MappedTo| C3
    N4 -->|MappedTo| C4
    C1 -->|ContainedIn| C5
    C2 -->|ContainedIn| C5
    C3 -->|ContainedIn| C5
    C4 -->|ContainedIn| C5
    C5 -->|HasUsage| C6
```
来源：[src/agentscope/model/_base.py:14-16]()、[src/agentscope/model/_utils.py:199-204]()

- **`ChatUsage`**：跟踪 token 数量和使用详情 [src/agentscope/model/_utils.py:9-9]()。
- **`FinishedReason`**：表示响应是成功完成（`COMPLETED`）、因长度停止，还是被中断（`INTERRUPTED`）[src/agentscope/model/_base.py:14-16]()。

### 流式累积
在流式传输期间，AgentScope 使用 `_StreamAccumulator` 高效合并增量。它通过将片段保留在列表中直到最终调用 `build()`，避免大型载荷带来的性能损失 [src/agentscope/model/_utils.py:199-204]()。

- **`_AccTextBlock`**：累积文本片段 [src/agentscope/model/_utils.py:22-41]()。
- **`_AccThinkingBlock`**：累积思维链片段并保留提供方特定的元数据 [src/agentscope/model/_utils.py:44-71]()。
- **`_AccToolCallBlock`**：累积 JSON 输入片段，并从起始增量中捕获工具 `name` [src/agentscope/model/_utils.py:74-100]()。
- **`_AccDataBlock`**：通过 `_AccBase64Source` 将 base64 增量解码为原始字节，然后在最后重新编码并完成 WAV 头部，从而处理音频流拼接 [src/agentscope/model/_utils.py:103-138]()、[src/agentscope/model/_utils.py:140-197]()。

来源：[src/agentscope/model/_base.py:14-16]()、[src/agentscope/model/_utils.py:22-197]()、[src/agentscope/model/_utils.py:199-204]()

## 凭据架构

凭据与模型逻辑解耦，从而实现安全处理和轻松轮换。每个 `ChatModelBase` 实例在初始化时都需要一个 `CredentialBase` 对象 [src/agentscope/model/_base.py:44-45]()。

`OpenAICredential` 等具体实现管理特定的 `api_key`（`SecretStr`）、组织字符串，以及提供方兼容网关所需的自定义基础 URL [src/agentscope/credential/_openai.py:17-30]()。基类定义了抽象方法，用于获取模型类并按提供方列出可用模型卡 [src/agentscope/credential/_base.py:18-145]()。

来源：[src/agentscope/model/_base.py:44-45]()、[src/agentscope/credential/_base.py:18-145]()、[src/agentscope/credential/_openai.py:17-30]()

## 模型卡 YAML 系统与发现

AgentScope 采用去中心化配置模式，模型定义以 YAML 文件形式存储在每个具体模型实现旁的提供方专用 `_models/` 目录中 [src/agentscope/model/_base.py:135-155]()。

`ModelCard` 类解析这些 YAML 声明，并通过 `ModelCard.from_yaml()` 将其与子类的内部 `Parameters` schema 关联 [src/agentscope/model/_base.py:165-170]()。`ChatModelBase.list_models()` 方法在运行时扫描该目录，动态呈现可用模型、上下文长度和参数默认值，而无需将模型目录硬编码到核心库中 [src/agentscope/model/_base.py:135-180]()。

来源：[src/agentscope/model/_base.py:135-180]()

## 提供方执行流程

下图展示模型请求的典型生命周期，从智能体发起调用到响应解析：

```mermaid
---
title: "Provider Execution Flow Sequence"
---
sequenceDiagram
    participant Agent as "Agent"
    participant Model as "ChatModelBase"
    participant API as "ProviderAPI"

    Agent->>Model: "__call__(messages, tools)"
    Model->>Model: "_format_tools(tools)"
    Model->>API: "_call_api()"
    API-->>Model: "StreamOrObjectResponse"
    Model->>Model: "_parse_stream_response() / _parse_completion_response()"
    Model-->>Agent: "ChatResponse | AsyncGenerator"
```
来源：[src/agentscope/model/_base.py:184-198]()

---

---

<!-- 3.2 -->
# 3.2 DashScope 集成
本页详细介绍 DashScope 模型适配器实现（`DashScopeChatModel`）[src/agentscope/model/_dashscope/_model.py:34-41]()，它提供与阿里云 DashScope API 的集成。该集成依赖 OpenAI 兼容端点（`compatible-mode/v1`），同时保留对 DashScope 特有功能的专门支持，例如深度思考（`thinking_enable`/`thinking_budget`）、多模态输入、带动态 WAV 头部的音频流式传输以及文本转语音（TTS）服务。

---

## 1. 概览与架构

`DashScopeChatModel` 类 [src/agentscope/model/_dashscope/_model.py:34-41]() 继承自 `ChatModelBase` [src/agentscope/model/_base.py:37-38]()，并初始化一个指向 DashScope 基础 URL 的底层 `openai.AsyncClient` [src/agentscope/model/_dashscope/_model.py:167-171]()。消息使用 `DashScopeChatFormatter` 进行格式化 [src/agentscope/model/_dashscope/_model.py:162-162]()，以匹配预期的 API 结构。

标题："DashScope Integration Architecture Bridge"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        Agent["AgentLoopAndIntent"]
        MsgObj["MsgObjects"]
    end

    subgraph "CodeEntitySpace"
        Formatter["DashScopeChatFormatter"]
        Model["DashScopeChatModel"]
        AsyncClient["openai.AsyncClient"]
        StreamParser["_parse_stream_response"]
        NonStreamParser["_parse_completion_response"]
        RespObj["ChatResponse"]
    end

    subgraph "ExternalCloudAPI"
        Endpoint["DashScopeCompatibleEndpoint"]
    end

    Agent --> MsgObj
    MsgObj --> Formatter
    Formatter --> Model
    Model --> AsyncClient
    AsyncClient --> Endpoint
    Endpoint --> StreamParser
    Endpoint --> NonStreamParser
    StreamParser --> RespObj
    NonStreamParser --> RespObj
    RespObj --> Agent
```
来源：[src/agentscope/model/_dashscope/_model.py:34-183]()

---

## 2. DashScopeCredential

DashScope 的身份验证和连接配置封装在 `DashScopeCredential` 中 [src/agentscope/credential/_dashscope.py:17-38]()。它管理 API 密钥和基础 URL 参数。

| 属性 | 默认值 | 说明 |
|-----------|---------------|-------------|
| `api_key` | 必填 | 包装为 `SecretStr` 的 DashScope API 密钥 [src/agentscope/credential/_dashscope.py:27-30]() |
| `base_url` | `https://dashscope.aliyuncs.com/compatible-mode/v1` | OpenAI 兼容端点 URL [src/agentscope/credential/_dashscope.py:32-38]() |

`DashScopeCredential` 暴露工厂方法以实例化关联模型，包括 `DashScopeChatModel` [src/agentscope/credential/_dashscope.py:41-46]()、嵌入模型 [src/agentscope/credential/_dashscope.py:63-67]() 以及 TTS 模型变体 [src/agentscope/credential/_dashscope.py:48-61]()。

来源：[src/agentscope/credential/_dashscope.py:1-67]()、[src/agentscope/model/_dashscope/_model.py:16-16]()

---

## 3. 参数与思考模式

`DashScopeChatModel.Parameters` [src/agentscope/model/_dashscope/_model.py:43-110]() 定义了生成请求的可配置参数，支持扩展推理和语音输出。

### 参数摘要
- `max_tokens`：最大输出 token 限制 [src/agentscope/model/_dashscope/_model.py:46-51]()。
- `thinking_enable`：用于启用推理输出的布尔标志 [src/agentscope/model/_dashscope/_model.py:53-57]()。
- `thinking_budget`：专门分配给推理/思考的 token 预算 [src/agentscope/model/_dashscope/_model.py:59-64]()。
- `temperature`、`top_p`、`top_k`：标准采样控制参数 [src/agentscope/model/_dashscope/_model.py:66-88]()。
- `parallel_tool_calls`：启用并行工具调用 [src/agentscope/model/_dashscope/_model.py:90-94]()。
- `voice`：为 omni 风格模型配置语音输出 [src/agentscope/model/_dashscope/_model.py:96-109]()。

### API 调用注入
执行期间，`_call_api` 会检查这些参数。如果 `thinking_enable` 处于启用状态，它会将推理配置追加到请求载荷中。

来源：[src/agentscope/model/_dashscope/_model.py:43-264]()

---

## 4. 多模态与音频支持

`DashScopeChatModel` 通过 OpenAI 兼容 schema 支持多模态输入（图像、视频），并处理音频流式输出。

### 音频处理数据流
1. **输入**：`Msg` 对象携带一个包含 `Base64Source` 或 `URLSource` 的 `DataBlock`。
2. **格式化**：`DashScopeChatFormatter` 将这些媒体内容序列化到 API 载荷中。
3. **音频流式传输**：对于 omni 模型，`delta.audio` 中返回的音频二进制分块会被处理并转换为 `DataBlock` 实例。流式 WAV 头部通过 `_build_streaming_wav_header` 动态生成 [src/agentscope/_utils/_audio.py:47-74]()，以确保音频播放流符合规范。

来源：[src/agentscope/model/_dashscope/_model.py:11-23]()、[src/agentscope/_utils/_audio.py:47-74]()

---

## 5. 响应解析与流式传输

`DashScopeChatModel` 将非流式补全和异步流式响应解析为 AgentScope 的 `ChatResponse` 对象，并使用内部模型工具中定义的累积器类（`_AccTextBlock`、`_AccThinkingBlock`、`_AccToolCallBlock`、`_AccDataBlock`）[src/agentscope/model/_utils.py:22-202]()。

### 非流式解析
`_parse_completion_response` 将推理内容提取到 `ThinkingBlock`，将消息文本提取到 `TextBlock`。

### 流式解析
`_parse_stream_response` 遍历来自 `openai.AsyncStream` 的分块，累积推理内容、文本内容、工具调用和音频流。

标题："DashScope Response and Stream Accumulation Bridge"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        AgentPrompt["AgentPromptAndIntent"]
    end

    subgraph "CodeEntitySpace"
        Chunk["openai.AsyncStreamChunk"]
        CheckReasoning["delta.reasoning_content"]
        CheckContent["delta.content"]
        CheckTools["delta.tool_calls"]
        CheckAudio["delta.audio"]
        Think["_AccThinkingBlock"]
        Text["_AccTextBlock"]
        Tools["_AccToolCallBlock"]
        Audio["_AccDataBlock"]
    end

    AgentPrompt --> Chunk
    Chunk --> CheckReasoning --> Think
    Chunk --> CheckContent --> Text
    Chunk --> CheckTools --> Tools
    Chunk --> CheckAudio --> Audio
```
来源：[src/agentscope/model/_dashscope/_model.py:266-412]()、[src/agentscope/model/_utils.py:22-202]()

---

## 6. 用量跟踪

Token 使用情况通过 `ChatUsage` 报告，并附加到生成的 `ChatResponse` 中。DashScope 的使用统计会在 API 返回时映射提示 token、补全 token 和推理 token。

来源：[src/agentscope/model/_dashscope/_model.py:317-333]()

---

## 7. 文本转语音（TTS）子系统

DashScope 集成提供专门的文本转语音类，支持非实时和实时 WebSocket 流式传输：
1. `DashScopeTTSModel`：标准的非实时语音合成。
2. `DashScopeRealtimeTTSModel`：低延迟的 WebSocket 流式语音合成。
3. `DashScopeCosyVoiceTTSModel`：CosyVoice 系列集成，支持高级声音克隆和流式输出。

来源：[src/agentscope/credential/_dashscope.py:48-61]()

---

---

<!-- 3.3 -->
# 3.3 OpenAI 与兼容 API
本页介绍 AgentScope 中的 OpenAI 模型集成套件，涵盖标准的 `OpenAIChatModel`、用于 Responses API 的专用 `OpenAIResponseModel`（包括推理项和允许的工具）、通过 `XAIChatModel` 实现 xAI 原生 gRPC 集成、DeepSeek 和 Moonshot 的专用参数，以及 Volcengine 等提供方的 OpenAI 兼容集成模式。

---

## 概览

OpenAI 集成层提供构建在 `ChatModelBase` 之上的统一对话模型适配器。AgentScope 通过 `OpenAIResponseModel` 为 `o3` 和 `o4-mini` 等模型支持 **Responses API**，同时提供 xAI 的原生 gRPC 集成（`XAIChatModel`）、DeepSeek 和 Moonshot 的专用参数，以及 Volcengine 等提供方的灵活兼容选项。

| 组件 | 文件路径 | 用途 |
|-----------|-----------|---------|
| `OpenAIChatModel` | [src/agentscope/model/_openai_chat/_model.py:38-112]() | 标准 Chat Completions API 封装，支持音频/图像和 OpenAI 兼容端点。 |
| `OpenAIResponseModel` | [src/agentscope/model/_openai_response/_model.py:53-104]() | Responses API 封装，支持原生思考与 `reasoning_item_id`。 |
| `DeepSeekChatModel` | [src/agentscope/model/_deepseek/_model.py:26-76]() | DeepSeek 集成，支持思考模式（`reasoning_content`）和结构化输出回退。 |
| `XAIChatModel` | [src/agentscope/model/_xai/_model.py:30-91]() | 使用官方 gRPC 客户端（`xai_sdk`）的 xAI 集成。 |
| `MoonshotChatModel` | [src/agentscope/model/_moonshot/_model.py:26-76]() | Moonshot（Kimi K2/K3）集成，支持推理强度和 Kimi 专用参数。 |
| `VolcengineChatModel` | [src/agentscope/model/_volcengine/_model.py:27-78]() | 火山引擎方舟（Volcengine Ark）集成，支持方舟专用的推理强度和思考参数。 |

来源：[src/agentscope/model/_openai_chat/_model.py:38-112]()、[src/agentscope/model/_openai_response/_model.py:53-104]()、[src/agentscope/model/_deepseek/_model.py:26-76]()、[src/agentscope/model/_xai/_model.py:30-91]()、[src/agentscope/model/_moonshot/_model.py:26-76]()、[src/agentscope/model/_volcengine/_model.py:27-78]()

---

## 模型实现

### OpenAIChatModel（Chat Completions）

`OpenAIChatModel` 通过 `openai.AsyncClient` 实现标准的 OpenAI Chat Completions API [src/agentscope/model/_openai_chat/_model.py:170-177]()。它支持多模态输入（图像和音频）以及并行工具调用。

**关键参数：**
- `thinking_enable`：是否为推理模型（例如 `o3`、`o4-mini`）启用推理 [src/agentscope/model/_openai_chat/_model.py:51-60]()。
- `reasoning_effort`：控制推理深度（`none`、`minimal`、`low`、`medium`、`high`、`xhigh`）[src/agentscope/model/_openai_chat/_model.py:61-72]()。
- `parallel_tool_calls`：是否启用并行工具调用 [src/agentscope/model/_openai_chat/_model.py:90-94]()。
- `voice`：为 omni 风格模型指定音频输出语音，并隐式配置 `modalities` [src/agentscope/model/_openai_chat/_model.py:96-109]()。

来源：[src/agentscope/model/_openai_chat/_model.py:38-177]()

### OpenAIResponseModel（Responses API）

`OpenAIResponseModel` 使用 OpenAI 较新的 Responses API（`client.responses.create`）。该 API 为推理、文本输出和函数调用参数提供一流的流式事件，因此非常适合 `o3` 和 `o4-mini` 等推理模型。
`OpenAIResponseModel.Parameters` 类为该模型定义了特定参数，包括 `max_tokens`、`thinking_enable` 和 `reasoning_effort` [src/agentscope/model/_openai_response/_model.py:62-101]()。`_dump_reasoning_item` 函数序列化推理项以便历史重放，并排除 `null` 值以防止 API 拒绝 [src/agentscope/model/_openai_response/_model.py:32-50]()。该模型使用 `OpenAICredential` 进行身份验证，并使用 `OpenAIResponseFormatter` 进行消息格式化 [src/agentscope/model/_openai_response/_model.py:106-163]()。

标题："OpenAI Responses API Execution Flow"
```mermaid
graph TD
    RequestConstruction["OpenAIResponseModel._call_api()"] --> Formatter["OpenAIResponseFormatter.format()"]
    Formatter --> APIClient["openai.AsyncClient.responses.create()"]
    
    APIClient --> ResponseStream["ResponseStreamEvent / Response"]
    ResponseStream --> ContentAccumulation["ContentAccumulation"]
    ContentAccumulation --> ThinkingBlock["ThinkingBlock"]
    ContentAccumulation --> TextBlock["TextBlock"]
    ContentAccumulation --> ToolCallBlock["ToolCallBlock"]
```

来源：[src/agentscope/model/_openai_response/_model.py:32-163]()、[tests/model_openai_response_test.py:177-193]()

### DeepSeekChatModel

`DeepSeekChatModel` 使用 OpenAI 兼容客户端集成 DeepSeek 模型 [src/agentscope/model/_deepseek/_model.py:130-136]()。它原生支持思考模式，在该模式下，思维链推理会在最终答案之前通过 `reasoning_content` 字段返回。

**关键参数：**
- `thinking_enable`：启用推理链输出 [src/agentscope/model/_deepseek/_model.py:39-47]()。
- `reasoning_effort`：控制推理深度（`high`、`max`），并为标准推理强度级别提供兼容映射 [src/agentscope/model/_deepseek/_model.py:49-58]()。

来源：[src/agentscope/model/_deepseek/_model.py:26-136]()

### XAIChatModel（gRPC xai_sdk）

`XAIChatModel` 使用官方 gRPC `xai_sdk` 客户端而不是 REST 端点连接 xAI 模型 [src/agentscope/model/_xai/_model.py:30-37]()。这提供了对服务端智能体工具（如网页搜索和代码执行）以及高级推理控制的原生访问。

**实现细节：**
- 使用 `xai_sdk.AsyncClient` 进行 gRPC 传输 [src/agentscope/model/_xai/_model.py:160-168]()。
- 使用 `XAIChatFormatter` 将 `Msg` 对象映射为 `xai_sdk` proto 消息 [src/agentscope/model/_xai/_model.py:144-145]()。
- 为 `grok-3-mini` 等模型支持 `reasoning_effort`（`low`、`medium`、`high`）[src/agentscope/model/_xai/_model.py:60-70]()。

来源：[src/agentscope/model/_xai/_model.py:30-91]()、[src/agentscope/model/_xai/_model.py:160-185]()

### MoonshotChatModel（Kimi K2/K3）

`MoonshotChatModel` 通过 OpenAI 兼容接口提供与 Moonshot AI 模型（包括 Kimi K2 和 K3 系列）的集成 [src/agentscope/model/_moonshot/_model.py:130-135]()。

**关键特性：**
- `thinking_enable`：切换思考模式（对 `kimi-k2-thinking` 始终启用）[src/agentscope/model/_moonshot/_model.py:39-47]()。
- `reasoning_effort`：专门为 `kimi-k3` 支持 `low`、`high` 和 `max` 推理强度级别 [src/agentscope/model/_moonshot/_model.py:49-57]()。

来源：[src/agentscope/model/_moonshot/_model.py:26-135]()

### VolcengineChatModel（方舟引擎）

`VolcengineChatModel` 通过 OpenAI 兼容接口连接火山引擎方舟（Volcengine Ark）模型 [src/agentscope/model/_volcengine/_model.py:132-138]()。

**关键参数：**
- `thinking_enable`：启用或禁用思考模式；未设置时，方舟使用其默认自动模式 [src/agentscope/model/_volcengine/_model.py:40-47]()。
- `reasoning_effort`：控制推理深度（`minimal`、`low`、`medium`、`high`），其中 `minimal` 会禁用推理 [src/agentscope/model/_volcengine/_model.py:49-59]()。

来源：[src/agentscope/model/_volcengine/_model.py:27-138]()

---

## 请求路由与代码架构

本节将自然语言概念（如用户聊天请求和流式响应）直接对应到代码中的实现实体。

标题："NLP Request Dispatching to Model Implementations"
```mermaid
graph TD
    UserRequest["UserChatRequest"] --> AgentLoop["AgentReActLoop"]
    AgentLoop --> BaseModel["ChatModelBase._call_api()"]
    BaseModel --> OpenAIChat["OpenAIChatModel._call_api()"]
    BaseModel --> ResponseModel["OpenAIResponseModel._call_api()"]
    BaseModel --> DeepSeekModel["DeepSeekChatModel._call_api()"]
    BaseModel --> XAIModel["XAIChatModel._call_api()"]
    BaseModel --> MoonshotModel["MoonshotChatModel._call_api()"]
    BaseModel --> VolcengineModel["VolcengineChatModel._call_api()"]
    OpenAIChat --> AsyncClientOpenAI["openai.AsyncClient.chat.completions.create"]
    ResponseModel --> AsyncClientResponse["openai.AsyncClient.responses.create"]
    DeepSeekModel --> AsyncClientDS["openai.AsyncClient.chat.completions.create"]
    MoonshotModel --> AsyncClientMoon["openai.AsyncClient.chat.completions.create"]
    VolcengineModel --> AsyncClientVolc["openai.AsyncClient.chat.completions.create"]
    XAIModel --> XAISdkClient["xai_sdk.AsyncClient"]
```

来源：[src/agentscope/model/_openai_chat/_model.py:38]()、[src/agentscope/model/_openai_response/_model.py:53]()、[src/agentscope/model/_deepseek/_model.py:26]()、[src/agentscope/model/_moonshot/_model.py:26]()、[src/agentscope/model/_volcengine/_model.py:27]()、[src/agentscope/model/_xai/_model.py:30]()

标题："Streaming Response Parsing and Block Accumulation"
```mermaid
graph TD
    StreamChunk["StreamingAPIChunk"] --> ModelParser["OpenAIResponseModel._call_api() / OpenAIChatModel"]
    ModelParser --> FormatterInvoke["OpenAIResponseFormatter.format()"]
    ModelParser --> ResponseBuilder["ChatResponse / ChatUsage"]
    ResponseBuilder --> ThinkingBlock["ThinkingBlock"]
    ResponseBuilder --> TextBlock["TextBlock"]
    ResponseBuilder --> ToolCallBlock["ToolCallBlock"]
```

来源：[src/agentscope/model/_openai_chat/_model.py:38]()、[src/agentscope/model/_openai_response/_model.py:53]()、[src/agentscope/formatter/_openai_response_formatter.py:162]()

---

## 技术架构

标题："OpenAI and Compatible Provider Class Hierarchy"
```mermaid
classDiagram
    class ChatModelBase {
        <<abstract>>
        +_call_api()
    }
    class OpenAIChatModel {
        +Parameters parameters
        +OpenAIChatFormatter formatter
        +_call_api()
    }
    class OpenAIResponseModel {
        +Parameters parameters
        +OpenAIResponseFormatter formatter
        +_call_api()
    }
    class DeepSeekChatModel {
        +Parameters parameters
        +DeepSeekChatFormatter formatter
        +_call_api()
    }
    class XAIChatModel {
        +Parameters parameters
        +XAIChatFormatter formatter
        +_call_api()
    }
    class MoonshotChatModel {
        +Parameters parameters
        +MoonshotChatFormatter formatter
        +_call_api()
    }
    class VolcengineChatModel {
        +Parameters parameters
        +VolcengineChatFormatter formatter
        +_call_api()
    }

    ChatModelBase <|-- OpenAIChatModel
    ChatModelBase <|-- OpenAIResponseModel
    ChatModelBase <|-- DeepSeekChatModel
    ChatModelBase <|-- XAIChatModel
    ChatModelBase <|-- MoonshotChatModel
    ChatModelBase <|-- VolcengineChatModel
```

来源：[src/agentscope/model/_openai_chat/_model.py:38]()、[src/agentscope/model/_openai_response/_model.py:53]()、[src/agentscope/model/_deepseek/_model.py:26]()、[src/agentscope/model/_xai/_model.py:30]()、[src/agentscope/model/_moonshot/_model.py:26]()、[src/agentscope/model/_volcengine/_model.py:27]()

---

---

<!-- 3.4 -->
# 3.4 Gemini 与 Anthropic 集成
本页详细介绍 AgentScope 2.0 中 Google Gemini、Anthropic Claude 和 Ollama 对话模型的技术实现与架构。内容涵盖各提供方特有的机制，包括 Gemini 的 JSON schema 清理和思考部分转换、Anthropic 基于事件的流式传输和思考签名，以及 Ollama 的本地异步客户端执行。

---

## 1. Gemini 集成（`GeminiChatModel`）

Gemini 集成通过 `GeminiChatModel` 依赖 `google-genai` SDK [src/agentscope/model/_gemini/_model.py:143]()，在 AgentScope 基于块的消息格式与 Gemini 基于 part 的内容结构之间进行转换。

### 架构与数据流

标题："Gemini Message and Schema Processing"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        NL["MsgObjects"]
    end
    
    subgraph "CodeEntitySpace"
        NL --> FM["GeminiChatFormatter.format"]
        FM --> FS["_flatten_json_schema"]
        FS --> SZ["_sanitize_schema_for_gemini"]
        SZ --> CA["GeminiChatModel._call_api"]
        CA --> GC["google.genai.Client"]
    end
    
    subgraph "GeminiAPISpace"
        GC --> RES["GenerateContentResponse"]
        RES --> PS["GeminiChatModel._parse_stream_response"]
        RES --> PC["GeminiChatModel._parse_completion_response"]
    end
    
    PS --> CR["ChatResponse"]
    PC --> CR
```
来源：[src/agentscope/model/_gemini/_model.py:143-284]()、[src/agentscope/_utils/_common.py:11]()

### 关键实现细节

- **JSON Schema 展平**：Gemini 工具声明不支持 `$defs` 或 `$ref` schema。`_flatten_json_schema` 工具函数 [src/agentscope/_utils/_common.py:11]() 会内联解析这些定义。
- **Schema 清理**：`_sanitize_schema_for_gemini` 函数 [src/agentscope/model/_gemini/_model.py:33-140]() 通过移除 `$schema` 和 `additionalProperties` [src/agentscope/model/_gemini/_model.py:97]()、将 `const` 关键字转换为单值 `enum` 数组 [src/agentscope/model/_gemini/_model.py:101-103]()，以及简化可空类型数组或 `anyOf` 联合类型 [src/agentscope/model/_gemini/_model.py:106-123]() 来清理 schema。
- **思考模式**：通过 `GeminiChatModel.Parameters` 中的 `thinking_enable` 和 `thinking_budget` 配置 [src/agentscope/model/_gemini/_model.py:156-167]()。API 返回的推理片段会直接映射到 `ThinkingBlock` 实例 [src/agentscope/message:16]() [tests/model_gemini_test.py:41-59]()。
- **工具调用**：工具定义通过 `_format_tools` 进行格式化 [src/agentscope/model/_gemini/_model.py:284]()，传入的函数调用会被解析为 `ToolCallBlock` 对象 [tests/model_gemini_test.py:154-187]()。

来源：[src/agentscope/model/_gemini/_model.py:33-284]()、[src/agentscope/_utils/_common.py:11]()、[tests/model_gemini_test.py:41-187]()

---

## 2. Anthropic 集成（`AnthropicChatModel`）

Anthropic 集成通过 `AnthropicChatModel` [src/agentscope/model/_anthropic/_model.py:27]() 连接 Claude 模型系列，实现扩展思考、事件驱动的流式传输和提示缓存跟踪。

### 架构与数据流

标题："Anthropic Message Processing Flow"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["MsgObjects"]
    end

    subgraph "CodeEntitySpace"
        NL --> FM["AnthropicChatFormatter.format"]
        FM --> PM["AnthropicChatModel._format_messages"]
        PM --> CL["anthropic.AsyncAnthropic"]
    end

    subgraph "AnthropicAPISpace"
        CL --> ES["EventStream"]
        ES --> PSR["AnthropicChatModel._parse_stream_response"]
        ES --> PCR["AnthropicChatModel._parse_completion_response"]
    end

    PSR --> TB["ThinkingBlockWithSignature"]
    PSR --> TX["TextBlock"]
    PSR --> TC["ToolCallBlock"]
```
来源：[src/agentscope/model/_anthropic/_model.py:27-230]()

### 关键实现细节

- **系统提示分离**：Anthropic 要求将系统指令作为单独的顶层参数，而不是交错在消息角色中。`AnthropicChatModel` 在格式化期间隔离系统消息 [src/agentscope/model/_anthropic/_model.py:230]()。
- **扩展思考控制**：支持 `thinking_mode`（`adaptive`、`enabled`、`disabled`）、`thinking_display` 和 `reasoning_effort` [src/agentscope/model/_anthropic/_model.py:59-96]()。验证逻辑确保 `max_tokens` 能容纳配置的思考预算 [src/agentscope/model/_anthropic/_model.py:215-224]()。
- **思考签名**：在 `ThinkingBlock` 元素上保留加密 `signature` 属性，以保持多轮推理的连续性 [tests/model_anthropic_test.py:51]() [tests/model_anthropic_test.py:198]()。
- **缓存跟踪**：通过 `ChatUsage` 捕获提示缓存指标（`cache_read_input_tokens` 和 `cache_creation_input_tokens`）[src/agentscope/model/_model_usage.py:20-21]() [tests/model_anthropic_test.py:73-74]()。
- **事件驱动流式传输**：解析 `message_start`、`content_block_start`、`content_block_delta` 和 `message_delta` 等事件中的流式增量 [tests/model_anthropic_test.py:6-7]()。

来源：[src/agentscope/model/_anthropic/_model.py:27-230]()、[tests/model_anthropic_test.py:6-198]()

---

## 3. Ollama 集成（`OllamaChatModel`）

`OllamaChatModel` [src/agentscope/model/_ollama/_model.py:25]() 通过 `ollama` Python 包与本地托管的开放权重模型交互。

### 实现与特性

- **参数映射**：将 `max_tokens` 等标准配置字段转换为 Ollama 的 `num_predict` 选项，同时转换 `temperature` 和 `thinking_enable` [src/agentscope/model/_ollama/_model.py:31-43]()。
- **思考与推理**：在 `client.chat` 执行期间为 DeepSeek-R1 等支持推理的模型配置推理标志（`think`）[src/agentscope/model/_ollama/_model.py:176]()。
- **工具执行**：将模型工具调用解析为 `ToolCallBlock` 实例，并原生接受字典形式的参数 [src/agentscope/message:15]() [tests/model_ollama_test.py:51-52]()。
- **异步流式传输**：利用 `ollama.AsyncClient` 迭代器逐步流式传输并聚合响应 [src/agentscope/model/_ollama/_model.py:114]() [src/agentscope/model/_ollama/_model.py:189]()。

来源：[src/agentscope/model/_ollama/_model.py:25-191]()、[tests/model_ollama_test.py:51-52]()

---

## 4. 提供方功能矩阵

| 特性 | Gemini（`GeminiChatModel`） | Anthropic（`AnthropicChatModel`） | Ollama（`OllamaChatModel`） |
| :--- | :--- | :--- | :--- |
| **思考块** | `thought: true` part [tests/model_gemini_test.py:50]() | `thinking` block + `signature` [tests/model_anthropic_test.py:50-51]() | `think: true` flag [src/agentscope/model/_ollama/_model.py:176]() |
| **流式传输机制** | 异步迭代器 [tests/model_gemini_test.py:111]() | 基于事件 [tests/model_anthropic_test.py:6]() | 异步迭代器 [tests/model_ollama_test.py:101]() |
| **系统提示处理** | 内容部分 / 配置 | 顶层参数 [src/agentscope/model/_anthropic/_model.py:230]() | 系统角色消息 |
| **工具选择模式** | `tool_config` [src/agentscope/model/_gemini/_model.py:284]() | `tool_choice` 参数 [src/agentscope/model/_anthropic/_model.py:228]() | `tools` 列表参数 [src/agentscope/model/_ollama/_model.py:183]() |

来源：[src/agentscope/model/_gemini/_model.py:143-284]()、[src/agentscope/model/_anthropic/_model.py:27-230]()、[src/agentscope/model/_ollama/_model.py:25-191]()、[tests/model_gemini_test.py:50-111]()、[tests/model_anthropic_test.py:6-51]()

---

---

<!-- 3.5 -->
# 3.5 消息格式化器
## 目的与范围

消息格式化器将 AgentScope 内部的 `Msg` 对象转换为各提供方特定的 API 格式。它们在 AgentScope 的多模态消息协议（`Msg`、`DataBlock`、`TextBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`）与外部 LLM 服务的 JSON 载荷约定之间架起桥梁。

主要职责包括：
- **格式转换**：将消息块转换为 API 特定的 schema（例如 OpenAI content parts、Gemini `parts`、Anthropic `content` 块）`[src/agentscope/formatter/_openai_formatter.py:30-78]`、`[src/agentscope/formatter/_gemini_formatter.py:32-62]`、`[src/agentscope/formatter/_anthropic_formatter.py:33-124]`。
- **上下文截断**：使用 token 计数与 FIFO 截断策略管理上下文窗口限制 `[src/agentscope/formatter/_truncated_formatter_base.py:18-82]`。
- **多智能体历史扁平化**：通过 `<history>` 标签与提示词前缀，将多智能体对话历史合并为标准 user-assistant 聊天 API `[src/agentscope/formatter/_formatter_base.py:20-46]`。
- **多模态处理**：将 `DataBlock` 来源（URL、base64 字符串、本地 `file://` URI）处理为内联 data URI 或多部分载荷 `[src/agentscope/formatter/_openai_formatter.py:80-121]`、`[src/agentscope/formatter/_gemini_formatter.py:64-110]`。

来源：`[src/agentscope/formatter/_formatter_base.py:20-46]`、`[src/agentscope/formatter/_truncated_formatter_base.py:18-51]`

---

## 格式化器架构

AgentScope 实现了一个类层次结构，以 `FormatterBase` 为根，并由 `TruncatedFormatterBase` 扩展。

### 格式化器层次结构

标题："MessageFormatterClassHierarchy"
```mermaid
graph TB
    subgraph BaseAbstractions["Base Abstractions"]
    FormatterBase["FormatterBase"]
    TruncatedFormatterBase["TruncatedFormatterBase"]
    end
    
    subgraph ChatFormatterImplementations["Chat Formatter Implementations"]
    OpenAIChatFormatter["OpenAIChatFormatter"]
    OpenAIResponseFormatter["OpenAIResponseFormatter"]
    DashScopeChatFormatter["DashScopeChatFormatter"]
    AnthropicChatFormatter["AnthropicChatFormatter"]
    GeminiChatFormatter["GeminiChatFormatter"]
    OllamaChatFormatter["OllamaChatFormatter"]
    MoonshotChatFormatter["MoonshotChatFormatter"]
    DeepSeekChatFormatter["DeepSeekChatFormatter"]
    VolcengineChatFormatter["VolcengineChatFormatter"]
    XAIChatFormatter["XAIChatFormatter"]
    end
    
    subgraph MultiAgentFormatterImplementations["Multi-Agent Formatter Implementations"]
    OpenAIMultiAgentFormatter["OpenAIMultiAgentFormatter"]
    DashScopeMultiAgentFormatter["DashScopeMultiAgentFormatter"]
    AnthropicMultiAgentFormatter["AnthropicMultiAgentFormatter"]
    GeminiMultiAgentFormatter["GeminiMultiAgentFormatter"]
    OllamaMultiAgentFormatter["OllamaMultiAgentFormatter"]
    MoonshotMultiAgentFormatter["MoonshotMultiAgentFormatter"]
    DeepSeekMultiAgentFormatter["DeepSeekMultiAgentFormatter"]
    VolcengineMultiAgentFormatter["VolcengineMultiAgentFormatter"]
    XAIMultiAgentFormatter["XAIMultiAgentFormatter"]
    end
    
    FormatterBase --> TruncatedFormatterBase
    TruncatedFormatterBase --> OpenAIChatFormatter
    TruncatedFormatterBase --> OpenAIResponseFormatter
    TruncatedFormatterBase --> DashScopeChatFormatter
    TruncatedFormatterBase --> AnthropicChatFormatter
    TruncatedFormatterBase --> GeminiChatFormatter
    TruncatedFormatterBase --> OllamaChatFormatter
    TruncatedFormatterBase --> MoonshotChatFormatter
    TruncatedFormatterBase --> DeepSeekChatFormatter
    TruncatedFormatterBase --> VolcengineChatFormatter
    TruncatedFormatterBase --> XAIChatFormatter
    
    TruncatedFormatterBase --> OpenAIMultiAgentFormatter
    TruncatedFormatterBase --> DashScopeMultiAgentFormatter
    TruncatedFormatterBase --> AnthropicMultiAgentFormatter
    TruncatedFormatterBase --> GeminiMultiAgentFormatter
    TruncatedFormatterBase --> OllamaMultiAgentFormatter
    TruncatedFormatterBase --> MoonshotMultiAgentFormatter
    TruncatedFormatterBase --> DeepSeekMultiAgentFormatter
    TruncatedFormatterBase --> VolcengineMultiAgentFormatter
    TruncatedFormatterBase --> XAIMultiAgentFormatter
```
来源：`src/agentscope/formatter/_formatter_base.py`、`src/agentscope/formatter/_truncated_formatter_base.py`、`src/agentscope/formatter/_openai_formatter.py`、`src/agentscope/formatter/_dashscope_formatter.py`、`src/agentscope/formatter/_anthropic_formatter.py`、`src/agentscope/formatter/_gemini_formatter.py`、`src/agentscope/formatter/_ollama_formatter.py`、`src/agentscope/formatter/_moonshot_formatter.py`、`src/agentscope/formatter/_deepseek_formatter.py`、`src/agentscope/formatter/_volcengine_formatter.py`、`src/agentscope/formatter/_xai_formatter.py`

### 基类职责

| 类 | 位置 | 关键功能 |
|-------|----------|-------------------|
| `FormatterBase` | `src/agentscope/formatter/_formatter_base.py` | 定义抽象 `format(msgs)` 接口、通过 `assert_list_of_msgs()` 进行输入校验，以及用于纯文本工具回退的 `convert_tool_result_to_string()` `[src/agentscope/formatter/_formatter_base.py:20-173]`。 |
| `TruncatedFormatterBase` | `src/agentscope/formatter/_truncated_formatter_base.py` | 在提供方特定序列化之前，集成 token 上限强制执行与 FIFO 消息丢弃 `[src/agentscope/formatter/_truncated_formatter_base.py:18-112]`。 |

来源：`[src/agentscope/formatter/_formatter_base.py:20-173]`、`[src/agentscope/formatter/_truncated_formatter_base.py:18-112]`

---

## 格式化器模式：Chat 与 Multi-Agent

格式化器根据其运行于单智能体聊天场景还是多智能体团队环境，以不同方式处理对话结构。

### ChatFormatter 模式
为参与者严格限定为用户与助手的单智能体聊天场景而设计 `[src/agentscope/formatter/_openai_formatter.py:189-193]`。
- **角色映射**：将 `Msg.role` 直接映射为 API 角色（`user`、`assistant`、`system`）`[src/agentscope/formatter/_openai_formatter.py:189-217]`。
- **块迭代**：按顺序处理内容块（`TextBlock`、`DataBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`）`[src/agentscope/formatter/_anthropic_formatter.py:33-172]`。

### MultiAgentFormatter 模式
为消息来自不同命名智能体的多智能体场景而设计。
- **历史合并**：将对等智能体的消息扁平化为统一的 `user` 角色载荷，并封装在 XML `<history>` 标签内 `[tests/formatter_ollama_test.py:127-162]`。
- **提示词前缀**：注入 `conversation_history_prompt`，为 LLM 提供角色与身份上下文 `[tests/formatter_ollama_test.py:31-35]`。

标题："ChatVsMultiAgentBridgeSpace"
```mermaid
graph TB
    subgraph NaturalLanguageSpace["Natural Language Space"]
    MsgUser["Msg(role='user',content='Hello')"]
    MsgAgentA["Msg(role='agentA',content='Hi')"]
    MsgAgentB["Msg(role='agentB',content='Hey')"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
    ChatF["ChatFormatter.format()"]
    MultiF["MultiAgentFormatter.format()"]
    Flatten["_flatten_history_with_tags()"]
    end

    MsgUser --> ChatF
    MsgAgentA --> MultiF
    MsgAgentB --> MultiF
    MultiF --> Flatten
```
来源：`[src/agentscope/formatter/_formatter_base.py:20-46]`、`[tests/formatter_ollama_test.py:31-162]`

---

## 面向 ReAct 的格式化逻辑

格式化器在 ReAct 智能体执行期间序列化交错的推理、工具调用与执行输出。

### 消息序列处理

`TruncatedFormatterBase` 将对话历史切分为：
1. **系统提示词**：初始化指令 `[src/agentscope/formatter/_truncated_formatter_base.py:84-88]`。
2. **对话轮次**：用户请求与智能体响应 `[src/agentscope/formatter/_truncated_formatter_base.py:90-94]`。
3. **工具序列**：`ToolCallBlock` 对象与对应的 `ToolResultBlock` 条目配对 `[src/agentscope/formatter/_truncated_formatter_base.py:96-103]`。

标题："ReActMessageMappingToCodeEntities"
```mermaid
graph TB
    subgraph NaturalLanguageSpace["Natural Language Space"]
    M1["Msg(role='system',content='You are...')"]
    M2["Msg(role='user',content='Search for...')"]
    M3["Msg(role='assistant',content=[ToolCallBlock])"]
    M4["Msg(role='assistant',content=[ToolResultBlock])"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
    FBase["TruncatedFormatterBase._format()"]
    FBlock["_format_agent_message()"]
    FTool["_format_tool_sequence()"]
    FSystem["_format_system_message()"]
    end

    M1 --> FSystem
    M2 --> FBlock
    M3 & M4 --> FTool
    FSystem & FBlock & FTool --> FBase
```
来源：`[src/agentscope/formatter/_truncated_formatter_base.py:84-112]`、`[src/agentscope/formatter/_openai_formatter.py:203-217]`

---

## 提供方特定实现

### OpenAI 与 OpenAIResponse 格式化器
- **OpenAIChatFormatter**：使用 `image_url` 与 `input_audio` 类型格式化多模态内容。本地 `file://` URL 会被加载并进行 base64 编码；远程 URL 则原样传递 `[src/agentscope/formatter/_openai_formatter.py:80-121]`。音频输入支持 `wav` 与 `mp3` 格式 `[src/agentscope/formatter/_openai_formatter.py:139-150]`。
- **OpenAIResponseFormatter**：面向 OpenAI 的 Responses API（`o3`、`o4-mini`），将 `TextBlock` 映射为 `input_text`/`output_text`，并通过 `reasoning_item_id` 保留 `ThinkingBlock` 元数据 `[src/agentscope/formatter/_openai_response_formatter.py:169-174]`。

来源：`[src/agentscope/formatter/_openai_formatter.py:27-184]`、`src/agentscope/formatter/_openai_response_formatter.py`

### DashScope 格式化器
在 OpenAI 兼容规范的基础上扩展了 `video_url` 支持与 `application/x-thinking` 推理内容集成 `[src/agentscope/formatter/_dashscope_formatter.py:27-62]`、`[src/agentscope/formatter/_dashscope_formatter.py:144-170]`。

来源：`[src/agentscope/formatter/_dashscope_formatter.py:27-176]`

### Gemini 格式化器
每个消息字典使用 `parts` 列表结构 `[src/agentscope/formatter/_gemini_formatter.py:150-155]`。
- **思考**：用 `{"thought": True, "text": ...}` 标记推理内容，同时过滤掉空的推理部分 `[src/agentscope/formatter/_gemini_formatter.py:199-203]`。
- **工具结果**：将工具输出序列化为 `role="user"` 消息下的 `function_response` 部分 `[tests/formatter_gemini_test.py:111-167]`。

来源：`[src/agentscope/formatter/_gemini_formatter.py:28-203]`、`[tests/formatter_gemini_test.py:111-167]`

### Anthropic 格式化器
严格要求 `thinking` 块上带有加密签名；来自非 Anthropic 提供方的无签名思考块会被丢弃，以防止 API 校验错误 `[src/agentscope/formatter/_anthropic_formatter.py:85-124]`。
- **工具使用**：将 `ToolCallBlock` 序列化为 `tool_use` 元素，并通过 `_json_loads_with_repair` 修复字典形式的输入 `[src/agentscope/formatter/_anthropic_formatter.py:164-172]`。
- **角色强制**：处理 `ToolResultBlock` 序列时强制 `role="user"` `[src/agentscope/formatter/_anthropic_formatter.py:60-73]`。

来源：`[src/agentscope/formatter/_anthropic_formatter.py:28-172]`、`[tests/formatter_anthropic_test.py:150-174]`

### Ollama 格式化器
- **图像**：将二进制数据块限制为 base64 编码的图像 `[src/agentscope/formatter/_ollama_formatter.py:61-100]`。
- **工具调用**：将工具调用参数格式化为字典而非 JSON 字符串 `[tests/formatter_ollama_test.py:105-112]`。

来源：`[src/agentscope/formatter/_ollama_formatter.py:28-100]`、`[tests/formatter_ollama_test.py:88-168]`

### Moonshot 格式化器
- **OpenAI 兼容**：继承自 `_OpenAIFormatterBase` `[src/agentscope/formatter/_moonshot_formatter.py:63]`。
- **保留思考**：专门处理 `ThinkingBlock` 内容，将其放入 assistant 消息的 `reasoning_content` 字段，这对 Moonshot 在 `kimi-k2.6` 等模型中的 "Preserved Thinking" 特性至关重要 `[src/agentscope/formatter/_moonshot_formatter.py:141-143]`。
- **媒体处理**：将所有媒体（图像、视频）转换为 base64 data URI，必要时下载远程 URL，因为 Moonshot 的视觉 API 不接受原始远程 URL `[src/agentscope/formatter/_moonshot_formatter.py:27-60]`。

来源：`[src/agentscope/formatter/_moonshot_formatter.py:27-185]`、`[tests/formatter_moonshot_test.py:106-111]`

### DeepSeek 格式化器
- **OpenAI 兼容**：继承自 `_OpenAIFormatterBase` `src/agentscope/formatter/_deepseek_formatter.py`。
- **工具调用**：将工具调用参数格式化为字典而非 JSON 字符串 `src/agentscope/formatter/_deepseek_formatter.py`。

来源：`src/agentscope/formatter/_deepseek_formatter.py`、`tests/formatter_deepseek_test.py`

### Volcengine 格式化器
- **OpenAI 兼容**：继承自 `_OpenAIFormatterBase` `src/agentscope/formatter/_volcengine_formatter.py`。
- **工具调用**：将工具调用参数格式化为字典而非 JSON 字符串 `src/agentscope/formatter/_volcengine_formatter.py`。

来源：`src/agentscope/formatter/_volcengine_formatter.py`、`tests/formatter_volcengine_test.py`

### xAI 格式化器
- **Protobuf 输出**：与众不同地返回一组 `xai_sdk` protobuf `Message` 对象而非普通字典，可直接与 `xai_sdk` gRPC 客户端兼容 `[src/agentscope/formatter/_xai_formatter.py:121-146]`。
- **图像处理**：将 `DataBlock` 图像转换为 `xai_sdk.chat.image` 对象，同时处理 base64 与 URL 两种来源 `[src/agentscope/formatter/_xai_formatter.py:70-98]`。
- **思考/提示块**：静默跳过 `ThinkingBlock`，并通过将 `HintBlock` 的内容作为用户消息追加来处理它 `[src/agentscope/formatter/_xai_formatter.py:165-179]`。

来源：`[src/agentscope/formatter/_xai_formatter.py:10-190]`、`[tests/formatter_xai_test.py:35-108]`

---

## Token 截断与 FIFO 策略

为避免上下文窗口溢出，`TruncatedFormatterBase` 应用一套 FIFO 截断工作流。

### 截断流程

标题："ContextTruncationWorkflow"
```mermaid
graph LR
    subgraph TokenManagementSystem["Token Management System"]
    TCounter["TokenCounterBase.count()"]
    TBase["TruncatedFormatterBase.format()"]
    TLogic["_truncate()"]
    end
    
    TCounter --> TBase
    TBase -->|If Over Limit| TLogic
    TLogic -->|Remove Oldest Msg| TBase
    TBase -->|If Under Limit| Result["Final Provider Dict"]
```
来源：`[src/agentscope/formatter/_truncated_formatter_base.py:47-82]`、`[src/agentscope/formatter/_truncated_formatter_base.py:150-177]`

---

---

<!-- 3.6 -->
# 3.6 流式、结构化输出与工具调用
本页详细说明 AgentScope 如何在流式与非流式执行模式下处理 LLM 响应。内容涵盖 `ChatResponse` 与 `ChatUsage` 数据结构、通过 Pydantic 模型生成结构化输出、工具选择模式（`tool_choice`）、JSON schema 扁平化，以及由 schema 引导的 JSON 参数修复。

---

## 流式执行与响应结构

AgentScope 实现了一套统一的流式架构，围绕 `ChatModelBase` 内的累加器模式构建。各提供方的实现会解析增量 API 流块，并更新一个累积的 `ChatResponse` 对象。

### 累加器模式与 `ChatResponse`
在流式执行期间，传入的块通过专门的变更方法累积到单个 `ChatResponse` 实例中：
- `append_text`：将文本增量累积到 `TextBlock` 中 [src/agentscope/model/_model_response.py:68-83]()。
- `append_thinking`：将推理增量以及提供方特定的额外属性（例如 Anthropic 签名）累积到 `ThinkingBlock` 中 [src/agentscope/model/_model_response.py:84-121]()。
- `append_tool_call`：将增量的 JSON 参数字符串累积到 `ToolCallBlock` 中 [src/agentscope/model/_model_response.py:123-164]()。
- `append_data_block`：将原始媒体字节累积到 base64 编码的 `DataBlock` 中 [src/agentscope/model/_model_response.py:166-190]()。

标题："Streaming Accumulator Flow"
```mermaid
graph TD
    APIStream["APIEventStream"] --> ParseChunk["_parse_stream_response"]
    ParseChunk --> UpdateAccumulator["UpdateContentBlocks"]
    UpdateAccumulator --> CheckLast["IsLastFlagCheck"]
    CheckLast --> YieldResponse["YieldChatResponse"]
    
    subgraph ChatResponseStructure ["ChatResponseStructure"]
        Content["content:List"]
        IsLast["is_last:bool"]
        Usage["usage:ChatUsage"]
        Reason["finished_reason:FinishedReason"]
    end
    
    YieldResponse --> ChatResponseStructure
    UpdateAccumulator -.->|"append_text"| Content
    UpdateAccumulator -.->|"append_thinking"| Content
    UpdateAccumulator -.->|"append_tool_call"| Content
    UpdateAccumulator -.->|"append_data_block"| Content
```
来源：[src/agentscope/model/_base.py:182-198]()、[src/agentscope/model/_model_response.py:32-190]()

### 响应与用量类
- **`ChatResponse`**：一个继承自 `DictMixin` 的 dataclass，封装响应内容块、`is_last` 标志、执行用量以及 `FinishedReason` [src/agentscope/model/_model_response.py:32-67]()。
- **`FinishedReason`**：定义完成状态（`COMPLETED` 与 `INTERRUPTED`）的枚举 [src/agentscope/model/_model_response.py:21-29]()。
- **`ChatUsage`**：跟踪消耗指标，包括输入 token、输出 token、执行时间以及缓存统计信息 [src/agentscope/model/_model_usage.py:19-30]()。

来源：[src/agentscope/model/_model_response.py:32-67]()、[src/agentscope/model/_model_usage.py:19-30]()、[src/agentscope/model/_model_response.py:21-29]()

---

## 使用 Pydantic 模型实现结构化输出

AgentScope 通过在智能体调用处接受 Pydantic `BaseModel` 类来支持结构化输出。

### Schema 注册与状态
结构化生成需求记录在 `ReplyContext` 中，它存储目标 Pydantic 模型或原始 JSON schema 字典 [src/agentscope/state/_state.py:182-196]()。当传入 Pydantic 类时，`_serialize_structured_schema` 会通过 `.model_json_schema()` 将其序列化 [src/agentscope/state/_state.py:197-203]()。

为确保跨 LLM 提供方的兼容性，schema 会经过净化处理：
- 剥离顶层与嵌套的 `title` 属性，以防止模型混淆。
- 在 PEP 563 下使用 `typing.get_type_hints` 动态解析字符串化的类型注解。
- 应用提供方特定的归一化处理（例如 Gemini 对 `$schema`、`additionalProperties` 的净化以及 `const` 转换）[src/agentscope/model/_gemini/_model.py:33-140]()。

来源：[src/agentscope/state/_state.py:182-203]()、[src/agentscope/model/_base.py:37-71]()、[src/agentscope/model/_gemini/_model.py:33-140]()

---

## 工具调用、ToolChoice 模式与 Schema 扁平化

### ToolChoice 模式
`tool_choice` 配置参数通过各提供方基础模块中定义的、经校验的字面量模式，控制模型如何选择工具（`auto`、`none`、`required` 或显式指定具名工具）[src/agentscope/model/_base.py:37-71]()。

### Schema 扁平化
工具参数定义中使用的复杂嵌套 Pydantic 结构会通过 `_flatten_json_schema()` 进行扁平化，以适配不支持任意嵌套层级的 LLM API [src/agentscope/_utils/_common.py:400-435]()。

来源：[src/agentscope/model/_base.py:37-71]()、[src/agentscope/_utils/_common.py:400-435]()

---

## JSON 参数修复（`_json_loads_with_repair`）

流式工具调用经常输出不完整的 JSON 载荷，或输出违反输入 schema 的参数类型（例如在需要整数的地方传入 `"42"`）。AgentScope 通过 `_json_loads_with_repair()` 解决此问题 [src/agentscope/_utils/_common.py:95-123]()。

### 修复工作流
1. **直接解析**：尝试标准 `json.loads()`。若存在 schema，则校验类型强制转换 [src/agentscope/_utils/_common.py:130-141]()。
2. **Schema 引导的修复**：使用 `json_repair.repair_json()`，配合 `stream_stable=True` 与提供的 `schema` 来纠正结构语法与不匹配的类型 [src/agentscope/_utils/_common.py:149-160]()。
3. **错误处理**：若修复失败或产生非法的 JSON 数字（`NaN`、`Infinity`），则抛出包含诊断提示的 `ToolJSONDecodeError` 异常，促使智能体在后续迭代中自我纠正 [src/agentscope/_utils/_common.py:172-202]()。

来源：[src/agentscope/_utils/_common.py:95-202]()、[tests/tool_argument_repair_test.py:61-143]()

---

## 代码实体映射

标题："Natural Language to Code Entity Space - Response Blocks"
```mermaid
graph TD
    subgraph NaturalLanguageSpace1 ["NaturalLanguageSpace"]
        UserPrompt["UserPrompt"]
        LLMThought["LLMReasoning"]
        LLMAnswer["LLMAnswer"]
    end

    subgraph CodeEntitySpace1 ["CodeEntitySpace"]
        MsgClass["agentscope.message.Msg"]
        ThinkingBlockClass["agentscope.message.ThinkingBlock"]
        TextBlockClass["agentscope.message.TextBlock"]
        ChatResponseClass["agentscope.model.ChatResponse"]
        ChatUsageClass["agentscope.model.ChatUsage"]
    end

    UserPrompt -.-> MsgClass
    LLMThought -.-> ThinkingBlockClass
    LLMAnswer -.-> TextBlockClass
    
    ThinkingBlockClass --> ChatResponseClass
    TextBlockClass --> ChatResponseClass
    ChatResponseClass --> ChatUsageClass
```
来源：[src/agentscope/model/_model_response.py:32-67]()、[src/agentscope/model/_model_usage.py:19-30]()

标题："Natural Language to Code Entity Space - Tool Execution and Repair"
```mermaid
graph TD
    subgraph NaturalLanguageSpace2 ["NaturalLanguageSpace"]
        ToolCall["ToolInvocationIntent"]
        MalformedJSON["IncompleteOrMalformedArgumentJSON"]
    end

    subgraph CodeEntitySpace2 ["CodeEntitySpace"]
        ToolCallBlockClass["agentscope.message.ToolCallBlock"]
        ChatResponseClass["agentscope.model.ChatResponse"]
        RepairFunc["agentscope._utils._common._json_loads_with_repair"]
        ErrorClass["agentscope.exception.ToolJSONDecodeError"]
    end

    ToolCall -.-> ToolCallBlockClass
    ToolCallBlockClass --> ChatResponseClass
    MalformedJSON -.-> RepairFunc
    RepairFunc -- "Failure" --> ErrorClass
```
来源：[src/agentscope/_utils/_common.py:95-202]()、[tests/tool_argument_repair_test.py:123-142]()

---

---

<!-- 3.7 -->
# 3.7 嵌入模型
AgentScope 中的嵌入模块为生成文本与多模态数据的向量表示提供了统一的、可用于生产的接口。它抽象了多种模型提供方，处理自动批处理与重试，支持多模态输入（`str`、`DataBlock`、`TextBlock`），并实现了一个本地缓存层以优化性能并降低 API 执行成本 [src/agentscope/embedding/_embedding_base.py:20-31]()。这些模型构成了检索增强生成（RAG）与长期记忆子系统的底层向量转换层。

来源：[src/agentscope/embedding/_embedding_base.py:20-31]()

---

## 1. 架构与基础抽象

AgentScope 中所有嵌入实现都派生自同一个基类，从而保证跨提供方一致的开发者体验与错误处理。

### EmbeddingModelBase
`EmbeddingModelBase` 定义了所有嵌入模型的核心契约 [src/agentscope/embedding/_embedding_base.py:34-52]()。它通过 `InputT` 使用泛型输入类型，以处理文本（`str`、`TextBlock`）与多模态（`DataBlock`）内容 [src/agentscope/embedding/_embedding_base.py:20-31]()。
- **自动批处理**：`__call__` 方法根据 `batch_size` 将传入载荷切分为块，通过 `asyncio.gather` 并发分发，并合并结果向量 [src/agentscope/embedding/_embedding_base.py:34-52]()。
- **重试逻辑**：它为批量 API 调用包装了重试机制 [src/agentscope/embedding/_embedding_base.py:34-52]()。子类通过重写 `_get_retryable_exceptions` 来指定提供方特定的瞬时错误 [src/agentscope/embedding/_embedding_base.py:50-52]()。
- **参数与维度**：`dimensions` 被视为实例上的一等必需属性，而非可调参数 [src/agentscope/embedding/_embedding_base.py:54-84]()。子类扩展嵌套的 `Parameters` 类以支持非维度设置（例如 Gemini 的 `task_type`）[src/agentscope/embedding/_embedding_base.py:54-68]()。

来源：[src/agentscope/embedding/_embedding_base.py:20-164]()

### EmbeddingResponse 与用量
嵌入操作的输出被包装在 `EmbeddingResponse` 实例中 [src/agentscope/embedding/_embedding_response.py:7-14]()：
- `embeddings`：浮点向量列表 [src/agentscope/embedding/_embedding_response.py:7-14]()。
- `usage`：记录 token 数量与已用执行时间的 `EmbeddingUsage` 对象 [src/agentscope/embedding/_embedding_usage.py:11]()。
- `source`：指示响应来自 `"api"` 还是 `"cache"` [src/agentscope/embedding/_embedding_response.py:7-14]()。

来源：[src/agentscope/embedding/_embedding_response.py:7-14]()、[src/agentscope/embedding/_embedding_usage.py:11]()

### 嵌入输入处理流程
下图展示了自然语言空间中的输入如何经由框架，流入代码实体空间中的具体嵌入模型实现。

**嵌入输入处理流程**
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserText["UserTextString"]
        UserImage["UserImageBlock"]
    end

    subgraph "CodeEntitySpace"
        Base["EmbeddingModelBase"]
        DashScope["DashScopeEmbeddingModel"]
        OpenAI["OpenAIEmbeddingModel"]
        Gemini["GeminiEmbeddingModel"]
        Ollama["OllamaEmbeddingModel"]
        Resp["EmbeddingResponse"]
    end

    UserText --> Base
    UserImage --> Base
    Base --> DashScope
    Base --> OpenAI
    Base --> Gemini
    Base --> Ollama
    DashScope --> Resp
    OpenAI --> Resp
    Gemini --> Resp
    Ollama --> Resp
```
来源：[src/agentscope/embedding/_embedding_base.py:20-89]()、[src/agentscope/embedding/_dashscope/_model.py:91-103]()、[src/agentscope/embedding/_openai/_model.py:16-43]()、[src/agentscope/embedding/_gemini/_model.py:67-87]()、[src/agentscope/embedding/_ollama/_model.py:15-24]()

---

## 2. 提供方实现

AgentScope 支持多个模型提供方，每个提供方都针对特定的 API 约束、输入载荷与限制进行配置。

| 提供方 | 类 | 输入类型 | 特性 |
| :--- | :--- | :--- | :--- |
| **DashScope** | `DashScopeEmbeddingModel` | `str \| DataBlock \| TextBlock` | 统一的文本与多模态处理，并具备内容感知批处理 [src/agentscope/embedding/_dashscope/_model.py:91-103]()。 |
| **OpenAI** | `OpenAIEmbeddingModel` | `str \| TextBlock` | 支持 `text-embedding-3-small/large` 及兼容端点，并提供 `pass_dimensions` 控制 [src/agentscope/embedding/_openai/_model.py:16-43]()。 |
| **Gemini** | `GeminiEmbeddingModel` | `str \| TextBlock \| DataBlock` | 使用 Google 的 `genai` SDK；在 `gemini-embedding-2` 上支持多模态输入 [src/agentscope/embedding/_gemini/_model.py:67-87]()。 |
| **Ollama** | `OllamaEmbeddingModel` | `str \| TextBlock` | 通过 Ollama 支持本地模型，并使用感知主机的缓存标识符 [src/agentscope/embedding/_ollama/_model.py:15-88]()。 |

来源：[src/agentscope/embedding/_dashscope/_model.py:91-103]()、[src/agentscope/embedding/_openai/_model.py:16-43]()、[src/agentscope/embedding/_gemini/_model.py:67-87]()、[src/agentscope/embedding/_ollama/_model.py:15-88]()

### DashScope 与 Gemini 多模态嵌入
- **DashScopeEmbeddingModel**：根据模型名前缀路由请求（例如 `qwen*-vl-embedding`、`multimodal-embedding-*`）[src/agentscope/embedding/_dashscope/_model.py:31-103]()。它重写 `__call__`，通过 `_MultimodalLimits` 对图像与视频施加按模型的请求限制 [src/agentscope/embedding/_dashscope/_model.py:40-81]()，并在工作线程上执行 SDK 调用，以保持事件循环不被阻塞 [tests/embedding_dashscope_test.py:163-182]()。
- **GeminiEmbeddingModel**：为 `gemini-embedding-2` 等模型路由多模态请求 [src/agentscope/embedding/_gemini/_model.py:31-87]()。它应用受 `_MultimodalLimits` 约束的内容感知批处理，对元素、图像、视频、音频与 PDF 分别设限 [src/agentscope/embedding/_gemini/_model.py:35-87]()。

来源：[src/agentscope/embedding/_dashscope/_model.py:31-103]()、[tests/embedding_dashscope_test.py:163-182]()、[src/agentscope/embedding/_gemini/_model.py:31-87]()

### OpenAI 与 Ollama 文本嵌入
- **OpenAIEmbeddingModel**：针对速率限制、超时与连接错误实现可重试的错误处理 [src/agentscope/embedding/_openai/_model.py:104-113]()，并将 API 返回项映射回输入索引 [src/agentscope/embedding/_openai/_model.py:155-168]()。
- **OllamaEmbeddingModel**：通过 `ollama.AsyncClient` 集成本地 Ollama 模型 [src/agentscope/embedding/_ollama/_model.py:15-88]()。它把解析后的客户端基础 URL 纳入缓存标识符，以防止跨主机缓存污染 [src/agentscope/embedding/_ollama/_model.py:84-129]()。

来源：[src/agentscope/embedding/_openai/_model.py:104-168]()、[src/agentscope/embedding/_ollama/_model.py:15-129]()

---

## 3. 嵌入缓存

为消除冗余计算，AgentScope 提供了一套直接集成到模型执行流水线中的嵌入缓存架构。

- **EmbeddingCacheBase**：定义 `retrieve`、`store`、`remove` 与 `clear` 接口的抽象基类 [src/agentscope/embedding/_file_cache.py:11-134]()。
- **FileEmbeddingCache**：文件系统后端，将标识符序列化为按 SHA-256 命名的 `.npy` 二进制文件 [src/agentscope/embedding/_file_cache.py:19-48]()。它通过 `_maintain_cache_dir` 维持严格的目录边界，强制文件数量与大小限制，同时优雅地跳过超大条目 [src/agentscope/embedding/_file_cache.py:151-171]()。

来源：[src/agentscope/embedding/_file_cache.py:11-171]()

**带缓存的嵌入执行流程**
```mermaid
sequenceDiagram
    participant App as "ApplicationCode"
    participant Model as "OpenAIEmbeddingModel"
    participant Cache as "FileEmbeddingCache"
    participant API as "OpenAIAPI"

    App->>Model: "__call__(inputs)"
    Note over Model: "Batch inputs and generate identifiers"
    Model->>Cache: "retrieve(identifier=api_kwargs)"
    alt "Cache Hit"
        Cache-->>Model: "return list[list[float]]"
        Model-->>App: "EmbeddingResponse (source='cache')"
    else "Cache Miss"
        Model->>API: "client.embeddings.create(**api_kwargs)"
        API-->>Model: "return response"
        Model->>Cache: "store(identifier=api_kwargs, embeddings=embeddings)"
        Model-->>App: "EmbeddingResponse (source='api')"
    end
```
来源：[src/agentscope/embedding/_openai/_model.py:140-179]()、[src/agentscope/embedding/_dashscope/_model.py:204-245]()、[src/agentscope/embedding/_file_cache.py:16-55]()

---

## 4. 在 RAG 流水线中的使用

嵌入模型在 AgentScope 的检索增强生成（RAG）系统中，充当人类可读语言与向量索引层之间的桥梁 [src/agentscope/embedding/_embedding_base.py:20-31]()。知识库模块在两个不同阶段使用这些模型：
1. **索引**：在将原始文档块与多模态数据块保存到向量存储之前，将其转换为稠密向量记录 [src/agentscope/embedding/_embedding_base.py:20-31]()。
2. **检索**：将用户查询转换为向量表示，以执行近似最近邻相似度搜索 [src/agentscope/embedding/_embedding_base.py:20-31]()。

来源：[src/agentscope/embedding/_embedding_base.py:20-31]()

**RAG 数据流：从文本到向量空间**
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserQuery["UserQueryString"]
        RawDoc["RawDocumentString"]
        ImageDoc["MultimodalImageBlock"]
    end

    subgraph "CodeEntitySpace"
        Embedder["DashScopeEmbeddingModel"]
        Cache["FileEmbeddingCache"]
        Response["EmbeddingResponse"]
        Record["VectorRecord"]
        VDB["MilvusLiteStore"]
    end

    RawDoc --> Embedder
    UserQuery --> Embedder
    ImageDoc --> Embedder
    Embedder --> Cache
    Cache --> Embedder
    Embedder --> Response
    Response --> Record
    Record --> VDB
```
来源：[src/agentscope/embedding/_embedding_base.py:146-200]()、[src/agentscope/embedding/_dashscope/_model.py:91-103]()、[src/agentscope/embedding/_openai/_model.py:16-168]()

---

---

<!-- 3.8 -->
# 3.8 文本转语音（TTS）模型
AgentScope 中的文本转语音（TTS）模块提供了一套统一、可直接用于生产环境的抽象，用于把智能体生成的文本转换为音频输出 [src/agentscope/tts/__init__.py:1-25]()。它既支持传统的非实时合成（批处理与流式输出），也支持通过 WebSocket 实现的低延迟实时流式输入合成 [src/agentscope/middleware/_tts_middleware.py:21-39]()。该系统通过 `TTSMiddleware` 直接集成到智能体推理循环中，将助手的文本块转换为流式音频数据块（`DataBlock`）[src/agentscope/middleware/_tts_middleware.py:21-118]()。

---

## 1. TTS 模型架构与基类（`TTSModelBase`）

抽象基类 `TTSModelBase` 为 AgentScope 中所有 TTS 提供方确立了标准接口、配置与生命周期管理 [src/agentscope/tts/_tts_base.py:18-31]()。

### 核心生命周期方法与模式
- **非实时模式（`realtime = False`）**：子类实现 `synthesize(text, **kwargs)`，它接收一个文本字符串并返回单个 `TTSResponse` 或一个 `AsyncGenerator[TTSResponse, None]` [src/agentscope/tts/_tts_base.py:187-191]()。`connect()`、`close()` 和 `push()` 都提供了默认的空操作实现，因此当这些钩子被调用时，非实时模型能够优雅降级 [tests/tts_dashscope_test.py:6-7]()、[tests/tts_dashscope_test.py:172-184]()。
- **实时模式（`realtime = True`）**：子类管理一个持久化的双向会话（例如 WebSocket 连接）。生命周期操作由异步上下文管理器（`__aenter__` 与 `__aexit__`）控制 [src/agentscope/tts/_tts_base.py:76-92]()：
  - `connect()`：建立与提供方服务的底层连接 [src/agentscope/tts/_tts_base.py:93-101]()。
  - `push(text)`：以非阻塞方式异步地将增量文本块推入当前活跃的合成队列 [src/agentscope/tts/_tts_base.py:112-138]()。
  - `synthesize()`：在实时模式下充当排空（drain）操作，阻塞直到所有已推入的 token 都被处理完毕、最终音频流完成 [src/agentscope/tts/_tts_base.py:187-198]()。
  - `close()`：清理资源并断开网络连接 [src/agentscope/tts/_tts_base.py:103-110]()。

`TTSResponse` 包装了结果 `DataBlock`（其中包含带有 `audio/wav` 等媒体类型的 `Base64Source`）、可选的 token/字符使用量统计（`TTSUsage`），以及一个 `is_last` 布尔标志 [src/agentscope/tts/__init__.py:4-6]()、[src/agentscope/tts/_dashscope/_realtime_model.py]()。

### 图：TTS 核心实体与数据流

标题："TTS 核心实体架构"
```mermaid
graph TD
    subgraph "Natural_Language_Space"
        A["Agent Text Output"] --> B["TTSMiddleware.on_reply()"]
    end

    subgraph "Code_Entity_Space"
        C["TTSModelBase"] --> |"manages lifecycle"| D["connect() / push() / synthesize() / close()"]
        C --> |"returns"| E["TTSResponse"]
        E --> |"contains"| F["DataBlock"]
        F --> |"wraps"| G["Base64Source"]
        E --> |"reports"| H["TTSUsage"]
    end

    B -.-> C
```

Sources: [src/agentscope/tts/__init__.py:4-6](), [src/agentscope/middleware/_tts_middleware.py:51-118](), [src/agentscope/tts/_tts_base.py:18-138](), [tests/tts_dashscope_test.py:6-7](), [tests/tts_dashscope_test.py:172-184]()

---

## 2. 提供方实现

AgentScope 内置了对 DashScope、Google Gemini 和 OpenAI 的集成 [src/agentscope/tts/__init__.py:7-13]()。

### DashScope 实现
- **`DashScopeTTSModel`**：使用 DashScope 服务的标准非实时及输出流式 TTS 模型 [src/agentscope/tts/__init__.py:9]()。当 `stream=False` 时，它会将 API 返回的各分块聚合为一个完整的 WAV 容器 [src/agentscope/tts/_dashscope/_model.py:146-180]()。
- **`DashScopeRealtimeTTSModel`**：通过底层实时端点，借助 WebSocket 实现实时流式输入合成 [src/agentscope/tts/__init__.py:10]()。它利用内部回调机制处理异步音频增量与线程同步事件 [src/agentscope/tts/_dashscope/_realtime_model.py]()。
- **`DashScopeCosyVoiceTTSModel`**：提供对 CosyVoice（`cosyvoice-v3-plus`、`cosyvoice-v3-flash`）等高级模型的访问，支持韵律控制、音色预设，以及通过 `_make_cosyvoice_callback_class()` 基于回调的音频累积 [src/agentscope/tts/__init__.py:8]()、[src/agentscope/tts/_dashscope/_cosyvoice_utils.py:41-45]()、[src/agentscope/tts/_dashscope/_cosyvoice_models/cosyvoice-v3-flash.yaml:1-23]()。

### Gemini 实现
- **`GeminiTTSModel`**：使用 Google GenAI 的 `generateContent` API 并采用音频响应模态 [src/agentscope/tts/__init__.py:12]()、[src/agentscope/tts/_gemini/_model.py]()。
- **PCM 封装**：由于 Gemini 返回的是原始 24kHz 单声道 16 位 PCM 字节，该模型会使用流式 WAV 头工具将其封装进自包含的 WAV 头中，使前端客户端能够直接播放生成的音频 [src/agentscope/tts/_gemini/_model.py]()。
- **流式输出**：支持基于生成器的响应结构，以逐块产出增量 `TTSResponse` [src/agentscope/tts/__init__.py:12]()。

### OpenAI 实现
- **`OpenAITTSModel`**：使用 OpenAI Audio Speech 端点实现文本转语音 [src/agentscope/tts/__init__.py:13]()、[src/agentscope/tts/_openai/_model.py:46-50]()。
- **格式与流式**：通过 `_media_types` 支持映射到相应 MIME 媒体类型的多种输出格式，并内置对单次聚合（`_aggregate`）与增量流式（`_stream`）两种方式的支持 [src/agentscope/tts/_openai/_model.py:24-31]()、[src/agentscope/tts/_openai/_model.py:177-205]()。

Sources: [src/agentscope/tts/__init__.py:7-13](), [src/agentscope/tts/_dashscope/_realtime_model.py](), [src/agentscope/tts/_dashscope/_cosyvoice_utils.py:41-45](), [src/agentscope/tts/_dashscope/_cosyvoice_models/cosyvoice-v3-flash.yaml:1-23](), [src/agentscope/tts/_openai/_model.py:24-50](), [src/agentscope/tts/_openai/_model.py:177-205](), [src/agentscope/tts/_gemini/_model.py](), [src/agentscope/tts/_dashscope/_model.py:146-180]()

---

## 3. 配置与发现（`TTSModelCard` 与凭据）

### 模型卡片与 YAML 发现
- **`TTSModelCard`**：封装 TTS 模型的元数据，包括模型名称、标签、支持的输入类型、输出类型以及可用音色列表 [src/agentscope/tts/__init__.py:5]()。
- **YAML 发现**：具体的 TTS 模型子类通过扫描提供方专属 `_models` 目录中的 YAML 配置文件（例如 `cosyvoice-v3-flash.yaml`）来实现发现 [src/agentscope/tts/_dashscope/_cosyvoice_models/cosyvoice-v3-flash.yaml:1-23]()、[src/agentscope/tts/_tts_base.py:140-184]()。

### 凭据映射
凭据继承自 `CredentialBase`，并通过 `get_tts_model_classes()` 声明对 TTS 的支持 [src/agentscope/credential/_dashscope.py:48-61]()。例如，`DashScopeCredential` 映射到 `DashScopeTTSModel`、`DashScopeRealtimeTTSModel` 和 `DashScopeCosyVoiceTTSModel` [src/agentscope/credential/_dashscope.py:48-61]()。

Sources: [src/agentscope/tts/__init__.py:5](), [src/agentscope/tts/_tts_base.py:140-184](), [src/agentscope/credential/_dashscope.py:48-61](), [src/agentscope/tts/_dashscope/_cosyvoice_models/cosyvoice-v3-flash.yaml:1-23]()

---

## 4. `TTSMiddleware` 与事件流

`TTSMiddleware` 拦截智能体的 `on_reply` 事件流，将文本生成转换为语音事件 [src/agentscope/middleware/_tts_middleware.py:21-58]()。

### 运行模式
1. **非实时路径（`realtime = False`）**：
   - 从传入的 `TextBlockDeltaEvent` 对象中累积文本 [src/agentscope/middleware/_tts_middleware.py:67-68]()。
   - 收到 `TextBlockEndEvent` 后，调用 `tts.synthesize(full_text)` 并发出 `DATA_BLOCK_START`、`DATA_BLOCK_DELTA` 和 `DATA_BLOCK_END` 事件 [src/agentscope/middleware/_tts_middleware.py:82-117]()。
2. **实时路径（`realtime = True`）**：
   - 对每个 `TextBlockDeltaEvent` 立即调用 `tts.push(delta)` [src/agentscope/middleware/_tts_middleware.py:69-70]()。
   - 收到 `TextBlockEndEvent` 后，调用 `tts.synthesize()` 刷新剩余的音频缓冲区，并发出相应的音频块事件 [src/agentscope/middleware/_tts_middleware.py:86-97]()。

### 图：中间件拦截与事件流

标题："TTSMiddleware 事件拦截流程"
```mermaid
sequenceDiagram
    participant Agent as "Agent.reply_stream()"
    participant Middleware as "TTSMiddleware.on_reply()"
    participant TTS as "TTSModelBase"
    participant Stream as "Event Stream Consumer"

    Agent->>Middleware: "TextBlockDeltaEvent(delta='Hello')"
    alt "realtime=True"
        Middleware->>TTS: "push('Hello')"
        TTS-->>Middleware: "TTSResponse(audio_chunk)"
        Middleware->>Stream: "DATA_BLOCK_START / DELTA"
    else "realtime=False"
        Note over Middleware: "Buffer text internally"
    end
    Middleware->>Stream: "TextBlockDeltaEvent('Hello')"

    Agent->>Middleware: "TextBlockEndEvent"
    alt "realtime=True"
        Middleware->>TTS: "synthesize() (drain)"
    else "realtime=False"
        Middleware->>TTS: "synthesize(full_text)"
    end
    TTS-->>Middleware: "TTSResponse(audio)"
    Middleware->>Stream: "DATA_BLOCK_START"
    Middleware->>Stream: "DATA_BLOCK_DELTA(audio)"
    Middleware->>Stream: "DATA_BLOCK_END"
    Middleware->>Stream: "TextBlockEndEvent"
```

Sources: [src/agentscope/middleware/_tts_middleware.py:21-174](), [tests/tts_middleware_test.py:49-124]()

---

## 5. 服务层与 `tts_model_router`

在服务应用层，TTS 模型通过 FastAPI 路由动态解析并暴露。

### 服务集成
- **模型解析**：诸如 `_resolve_tts_class` 的辅助函数会检查凭据类型与模型名称，以实例化正确的 `TTSModelBase` 子类 [tests/tts_dashscope_test.py:27-35]()。
- **`tts_model_router`**：暴露用于列出受支持 TTS 模型、查询已配置凭据下的音色目录，以及在多租户应用部署中执行音频合成校验的端点。

### 图：服务路由与解析

标题："TTS 服务路由与解析"
```mermaid
graph TD
    subgraph "Natural_Language_Space"
        A["Client API Request"] --> B["tts_model_router"]
    end

    subgraph "Code_Entity_Space"
        B --> C["_resolve_tts_class()"]
        C --> D["CredentialBase.get_tts_model_classes()"]
        D --> E["DashScopeCredential"]
        E --> F["DashScopeTTSModel"]
        F --> G["TTSModelBase"]
    end
```

Sources: [tests/tts_dashscope_test.py:27-35](), [src/agentscope/credential/_dashscope.py:48-61]()

---

---

<!-- 3.9 -->
# 3.9 分类器模型
## 目的与范围
`agentscope.classifier` 包为 AgentScope 2.0 提供了一个类型化、概率化的分类接口。与返回自由文本的标准聊天模型不同，分类器模型会针对一组具名的类型化问题来评估结构化输入（文本、JSON 状态或多模态图像块），并返回概率分布、置信度分数、期望值以及明确的拒答。本页详细介绍核心抽象（`ClassifierModelBase`）、与提供方无关的问题与响应类型、用量跟踪，以及具体的 `OpenAIClassifierModel` 与 `JevClassifierModel` 实现。

Sources: `src/agentscope/classifier/__init__.py:1-41`()

---

## 分类器基础架构
所有分类器模型都继承自抽象基类 `ClassifierModelBase`。它定义了通用的初始化流程以及用于模型执行的抽象 `__call__` 方法。

*   `ClassifierModelBase`：抽象基类，接收一个 `CredentialBase` 实例、一个模型名称字符串以及可选的提供方专属参数 `[src/agentscope/classifier/_base.py:13-38]()`。
*   `ClassifierModelBase.Parameters`：用于存放提供方专属配置选项的内部容器 `[src/agentscope/classifier/_base.py:16-17]()`。
*   `__call__`：异步抽象方法，接收输入状态（`str | dict`）、一组具名 `ClassifierQuestion` 对象的映射以及任意关键字参数，返回规范化的 `ClassifierResponse` `[src/agentscope/classifier/_base.py:39-59]()`。

### 分类器模型继承关系与核心接口
```mermaid
graph TD
    A["ClassifierModelBase"] --> B["OpenAIClassifierModel"]
    A --> C["JevClassifierModel"]
    A --> D["__init__(credential,model,parameters)"]
    A --> E["__call__(state,questions,**kwargs)"]
```
Sources: `src/agentscope/classifier/_base.py:13-60`(), `src/agentscope/classifier/_openai/_model.py:125-171`(), `src/agentscope/classifier/_jev/_model.py:70-123`()

---

## 问题类型与判定标准
该包使用 Pydantic 定义了与提供方无关的问题模式（schema）。每种问题类型都通过 `model_config = ConfigDict(extra="forbid")` 进行校验。

*   `BinaryCriteria`：二元问题中正向（`true`）与负向（`false`）结果的可选描述 `[src/agentscope/classifier/_question.py:8-18]()`。
*   `BinaryQuestion`：一个问题，评估结果为 0 到 1 之间的概率。包含可选的 `instructions` 与 `criteria` `[src/agentscope/classifier/_question.py:20-33]()`。
*   `ChoiceQuestion`：一个问题，从一组选项中选出某个具名备选项（`dict[str, str | None]`），最小长度强制为 1 `[src/agentscope/classifier/_question.py:35-48]()`。
*   `ScoreQuestion`：一个问题，使用从 0 分开始的有序评分标准列表（`list[str]`）给出期望分数 `[src/agentscope/classifier/_question.py:50-63]()`。
*   `ClassifierQuestion`：由 `BinaryQuestion`、`ChoiceQuestion` 和 `ScoreQuestion` 组成的可辨识 `TypeAlias` 联合类型 `[src/agentscope/classifier/_question.py:65-69]()`。

### 问题模式层级
```mermaid
graph TD
    Q["ClassifierQuestion"] --> B["BinaryQuestion"]
    Q --> C["ChoiceQuestion"]
    Q --> S["ScoreQuestion"]
    B --> BC["BinaryCriteria"]
```
Sources: `src/agentscope/classifier/_question.py:8-69`(), `tests/classifier_test.py:44-90`()

---

## 答案、响应与用量类型
分类器的输出会被规范化与提供方无关的响应和答案数据结构。

*   `BinaryAnswer`：包含 0 到 1 之间的 `probability` 浮点数，以及设置为 `"binary_answer"` 的 `type` 判别字段 `[src/agentscope/classifier/_response.py:13-22]()`。
*   `ChoiceAnswer`：包含所选备选项（`choice`）、提供方报告的 `confidence`，以及一个 `probabilities` 字典 `[src/agentscope/classifier/_response.py:26-41]()`。
*   `ScoreAnswer`：包含按概率加权的期望 `score`、`confidence`、以整数为键的评分标准 `legend`，以及各分数层级的 `probabilities` `[src/agentscope/classifier/_response.py:45-70]()`。
*   `RefusalAnswer`：表示对某个特定问题的拒答，且独立于其他答案，其 `type` 设置为 `"refusal_answer"` `[src/agentscope/classifier/_response.py:73-80]()`。
*   `ClassifierAnswer`：由 `BinaryAnswer | ChoiceAnswer | ScoreAnswer | RefusalAnswer` 组成的 `TypeAlias` 联合类型 `[src/agentscope/classifier/_response.py:82-85]()`。
*   `ClassifierResponse`：顶层容器，包含 `model` 标识符、将问题名称映射到 `ClassifierAnswer` 实例的 `content` 字典、可选的 `ClassifierUsage`、生成的 `id`、`created_at` 时间戳以及 `metadata` `[src/agentscope/classifier/_response.py:88-115]()`。
*   `ClassifierUsage`：跟踪实际执行耗时 `time`、可选的 `input_tokens` 以及可选的 `output_tokens` `[src/agentscope/classifier/_usage.py:1-25]()`。

Sources: `src/agentscope/classifier/_response.py:1-116`()

---

## OpenAI 分类器实现
`OpenAIClassifierModel` 将 OpenAI 的 Decisions API 集成到 AgentScope 中。它要求 `openai>=3.26.0` `[src/agentscope/classifier/_openai/_model.py:125-135]()`。

### SDK 转换与输入转换
*   `_to_sdk_question(name: str, question: ClassifierQuestion)`：将二元问题转换为谓词（predicate）、将选择题转换为选项、将评分题转换为评分层级 `[src/agentscope/classifier/_openai/_model.py:30-62]()`。
*   `_from_sdk_answer(answer: Any)`：将 SDK 的谓词、选择、评分与拒答响应转换为 AgentScope 的 `BinaryAnswer`、`ChoiceAnswer`、`ScoreAnswer` 与 `RefusalAnswer` 实例 `[src/agentscope/classifier/_openai/_model.py:65-90]()`。
*   `_to_sdk_input(state: str | dict | list[TextBlock | DataBlock])`：将文本字符串、JSON 字典或有序的文本与 base64 图像数据块转换为 Decisions 端点接受的输入载荷 `[src/agentscope/classifier/_openai/_model.py:92-123]()`。

### OpenAI 决策流程（自然语言空间到代码实体空间）
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["UserTextOrImagePrompt"]
    end

    subgraph "CodeEntitySpace"
        S["ClassifierQuestion"] -->|"_to_sdk_question()"| SDKQ["OpenAIDecisionsQuestion"]
        ST["str | dict | blocks"] -->|"_to_sdk_input()"| SDICK["DecisionsInputPayload"]
        SDKQ --> CLI["openai.AsyncOpenAI.decisions.create()"]
        SDICK --> CLI
        CLI -->|"_from_sdk_answer()"| ANS["ClassifierAnswer"]
        ANS --> RES["ClassifierResponse"]
    end

    NL --> ST
    NL --> S
```
Sources: `src/agentscope/classifier/_openai/_model.py:30-123`(), `tests/classifier_openai_test.py:38-174`()

---

## Jev 分类器实现
`JevClassifierModel` 将 TypeSafe 的 Jev System One API 集成到 AgentScope 中。它需要可选的 `typesafe-sdk` 依赖 `[src/agentscope/classifier/_jev/_model.py:70-111]()`。

### SDK 转换层
AgentScope 的问题与答案对象会与 TypeSafe SDK 模型之间进行相互转换：

*   `_to_sdk_question(question: ClassifierQuestion)`：将 `BinaryQuestion` 转换为 TypeSafe 的 `Noul` 原语、将 `ChoiceQuestion` 转换为 `Choice`、将 `ScoreQuestion` 转换为 `Score` `[src/agentscope/classifier/_jev/_model.py:26-47]()`。
*   `_from_sdk_answer(answer: Any)`：将 SDK 的答案类型转换为 AgentScope 的 `BinaryAnswer`、`ChoiceAnswer` 和 `ScoreAnswer` `[src/agentscope/classifier/_jev/_model.py:49-68]()`。

### Jev 问题转换流程（自然语言空间到代码实体空间）
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NLQ["UserQuestionsAndCriteria"]
    end

    subgraph "CodeEntitySpace"
        Q["ClassifierQuestion"] -->|"_to_sdk_question()"| SDKQ["typesafe_sdk_Primitive"]
        SDKQ --> SDK["AsyncTypeSafeClient.system_one()"]
        SDK -->|"_from_sdk_answer()"| ANS["ClassifierAnswer"]
        ANS --> RES["ClassifierResponse"]
    end

    NLQ --> Q
```
Sources: `src/agentscope/classifier/_jev/_model.py:26-68`(), `tests/classifier_jev_test.py:30-170`()

### 调用与执行流程
当调用 `JevClassifierModel.__call__` 时：
1. 使用 `perf_counter()` 记录起始实际时间 `[src/agentscope/classifier/_jev/_model.py:146]`。
2. 将执行委托给 `self.client.system_one(...)`，并传入状态与映射后的问题 `[src/agentscope/classifier/_jev/_model.py:148-158]()`。
3. 将原始 SDK 响应包装进规范化的 `ClassifierResponse`，并填入用量统计与延迟指标 `[src/agentscope/classifier/_jev/_model.py:159-170]()`。

### Jev 分类器执行流程
```mermaid
graph TD
    Call["JevClassifierModel.__call__(state,questions)"] --> Start["perf_counter()"]
    Start --> SDKCall["AsyncTypeSafeClient.system_one()"]
    SDKCall --> MapAns["_from_sdk_answer() for each answer"]
    MapAns --> BuildResp["ClassifierResponse and ClassifierUsage"]
```
Sources: `src/agentscope/classifier/_jev/_model.py:124-171`(), `tests/classifier_jev_test.py:30-170`()

---

---

<!-- 3.10 -->
# 3.10 模型路由
## 目的与范围

本页介绍 AgentScope 2.0 中的模型路由与解析架构。具体而言，它详细说明了 `ModelRouterMiddleware` 与 `ChatModelCandidate`，它们通过文本分类或结构化回退生成来实现按请求的动态模型选择 [src/agentscope/middleware/_model_router.py:23-158]()，以及应用层的模型工厂服务（`get_model` 与 `get_realtime_model`），这些服务根据持久化的用户凭据与配置记录构造并配置聊天模型与实时模型实例 [src/agentscope/app/_service/_model.py:11-145]()。

Sources: `src/agentscope/middleware/_model_router.py:23-158](), `src/agentscope/app/_service/_model.py:11-146`()

---

## 模型路由器架构与候选模型

模型路由子系统允许智能体通过分类器模型（`ClassifierModelBase`）或结构化输出聊天模型（`ChatModelBase`）分析用户输入文本，从而按请求动态切换其底层聊天模型 [src/agentscope/middleware/_model_router.py:37-43]()。

### `ChatModelCandidate`

`ChatModelCandidate` 是一个配置数据类，定义了一个具名候选模型以及选择该模型的标准 [src/agentscope/middleware/_model_router.py:23-36]()。

*   `name`（`str`）：分类器返回的稳定唯一标识符 [src/agentscope/middleware/_model_router.py:27-28]()。
*   `model`（`ChatModelBase`）：当该候选模型被选中时使用的具体聊天模型实例 [src/agentscope/middleware/_model_router.py:30-31]()。
*   `description`（`str`）：说明该候选模型何时适用的自然语言标准文本 [src/agentscope/middleware/_model_router.py:33-34]()。

### `ModelRouterMiddleware`

`ModelRouterMiddleware` 继承自 `MiddlewareBase`，并拦截智能体的 `on_reply` 钩子 [src/agentscope/middleware/_model_router.py:37-89]()。在初始化期间，它会校验候选名称是否唯一，使用这些标准描述编译一个 `ChoiceQuestion`，并为结构化回退生成准备 JSON 模式 [src/agentscope/middleware/_model_router.py:45-82]()。

Sources: `src/agentscope/middleware/_model_router.py:23-83](), `tests/middleware_model_router_test.py:26-28`()

---

## 路由执行流程与回退

当智能体处理一次回复时，`ModelRouterMiddleware.on_reply` 会执行一系列检查，以决定是保留现有的已路由模型、对新输入进行分类，还是回退到智能体的默认模型 [src/agentscope/middleware/_model_router.py:84-111]()。

### 图：模型路由执行流程（自然语言空间到代码实体空间）

```mermaid
graph TD
    AgentReply["Agent.reply_stream()"] --> RouterOnReply["ModelRouterMiddleware.on_reply()"]
    RouterOnReply --> CheckNew{"Is New Reply?"}
    CheckNew -- "No / Resuming" --> RetrieveRouted["agent.state.middle_context[key]"]
    CheckNew -- "Yes" --> EmitStart["Emit ReplyStartEvent"]
    EmitStart --> RouterMethod["ModelRouterMiddleware._route()"]
    RouterMethod --> CheckClassifier{"ClassifierModelBase?"}
    CheckClassifier -- "Yes" --> CallClassifier["ClassifierModelBase.__call__()"]
    CheckClassifier -- "No" --> CallStructured["ChatModelBase.generate_structured_output()"]
    CallClassifier --> CheckChoice{"Valid ChoiceAnswer?"}
    CallStructured --> CheckChoice
    CheckChoice -- "Yes" --> SetModel["agent.model = _models[name]"]
    CheckChoice -- "No / Error" --> FallbackModel["Keep original agent.model"]
    SetModel --> YieldEvents["Yield Reply Events"]
    FallbackModel --> YieldEvents
    RetrieveRouted --> YieldEvents
    YieldEvents --> RestoreModel["Restore original agent.model (finally block)"]
```

Sources: `src/agentscope/middleware/_model_router.py:84-150](), `tests/middleware_model_router_test.py:92-186`()

### 关键路由方法

*   `on_reply`：管理请求生命周期，在事件生成期间将 `agent.model` 切换为选中的候选模型，并在 `finally` 块中恢复原始模型 [src/agentscope/middleware/_model_router.py:84-110]()。
*   `_route`：使用专用的 `ClassifierModelBase` 或回退的结构化生成来评估最新的用户文本 [src/agentscope/middleware/_model_router.py:112-150]()。如果分类失败或返回未知的候选名称，会通过 `logger.warning` 记录一条警告，并保留智能体的主模型 [src/agentscope/middleware/_model_router.py:135-147]()。
*   `_latest_user_text`：从输入载荷中提取最近一条角色为 `"user"` 的消息的文本内容 [src/agentscope/middleware/_model_router.py:151-158]()。

Sources: `src/agentscope/middleware/_model_router.py:84-158`()

---

## 应用层模型服务

在应用层，聊天模型与实时模型通过 `get_model`、`get_realtime_model` 等工厂函数，根据持久化配置与已存储凭据动态构造 [src/agentscope/app/_service/_model.py:11-145]()。

### 图：应用层模型解析（自然语言空间到代码实体空间）

```mermaid
graph TD
    ApiRequest["API Request / Agent Session"] --> GetModelFunc["get_model(user_id, config, access)"]
    GetModelFunc --> ResolveCred["ResourceAccessService.resolve_credential()"]
    ResolveCred --> CredFactory["CredentialFactory.from_dict()"]
    CredFactory --> GetChatClass["credential.get_chat_model_classes()"]
    GetChatClass --> InitParams["model_cls.Parameters()"]
    InitParams --> InstantiateModel["model = model_cls(credential, model, parameters)"]
    InstantiateModel --> ListCards["model_cls.list_models()"]
    ListCards --> CheckCard{"Matching Model Card Found?"}
    CheckCard -- "Yes" --> OverrideProps["Override context_size and input_types"]
    CheckCard -- "No" --> KeepDefaults["Keep Class Defaults"]
    OverrideProps --> ReturnModel["Return ChatModelBase instance"]
    KeepDefaults --> ReturnModel
```

Sources: `src/agentscope/app/_service/_model.py:11-90](), `tests/service_model_test.py:51-121`()

### 模型工厂机制

*   **凭据解析**：`ResourceAccessService.resolve_credential` 为发起请求的用户（`user_id`）解析凭据记录，并遵循多租户共享规则 [src/agentscope/app/_service/_model.py:45-48]()。
*   **实例化**：`CredentialFactory.from_dict` 重建凭据实例，随后该实例通过 `get_chat_model_class()` 或 `get_realtime_model_classes()` 提供正确的模型类 [src/agentscope/app/_service/_model.py:50-61]()、[src/agentscope/app/_service/_model.py:117]()。
*   **模型卡片覆盖**：工厂会检查内置模型卡片（`model_cls.list_models()`），若发现匹配的卡片，则覆盖模型的 `context_size` 及其格式化器的 `input_types` [src/agentscope/app/_service/_model.py:77-87]()。

Sources: `src/agentscope/app/_service/_model.py:11-146](), `tests/service_model_test.py:51-176`()

---

---

<!-- 3.11 -->
# 3.11 语音识别（ASR）模型
本页旨在记录 `agentscope.asr` 包，它在 AgentScope 中为自动语音识别（ASR）模型提供了统一的抽象框架。内容涵盖批处理转写工作流、实时流式音频输入能力、基础接口、响应容器、模型卡片元数据加载器，以及具体集成，例如 OpenAI 的转写模型（`gpt-4o-transcribe` 和 `gpt-4o-mini-transcribe`）。

---

## 1. 核心抽象

ASR 子系统围绕三个核心组件展开：定义执行契约的 `ASRModelBase` [src/agentscope/asr/_asr_base.py:19-30]()；封装转写结果的 `ASRResponse` [src/agentscope/asr/_asr_response.py:13-35]()；以及负责从 YAML 配置文件解析元数据与能力的 `ASRModelCard` [src/agentscope/asr/_asr_model_card.py:10-63]()。

### ASRModelBase 接口

`ASRModelBase` 是所有语音识别模型的抽象基类 [src/agentscope/asr/_asr_base.py:19-30]()。它负责异步上下文管理，并为具体实现声明抽象钩子。

*   **初始化**：配置底层模型名称、凭据以及提供方专属参数 [src/agentscope/asr/_asr_base.py:51-71]()。
*   **异步上下文管理器**：`__aenter__` 与 `__aexit__` 方法通过进入时自动调用 `connect()`、退出时自动调用 `close()`（即使发生异常时也会调用）来管理实时模型的连接 [src/agentscope/asr/_asr_base.py:72-109]()。批处理模型会跳过这些生命周期钩子。
*   **发现**：`list_models()` 会扫描实现目录中的 `.yaml` 文件，实例化 `ASRModelCard` 对象，并按实时能力对其进行过滤 [src/agentscope/asr/_asr_base.py:160-198]()。

```mermaid
graph TD
    ASRModelBase["ASRModelBase"] --> OpenAIASRModel["OpenAIASRModel"]
    ASRModelBase --> CustomRealtimeASRModel["CustomRealtimeASRModel"]
    
    subgraph "Lifecycle_And_Methods"
        aenter["__aenter__()"] --> connect["connect()"]
        push["push(audio)"] --> resp["ASRResponse"]
        transcribe["transcribe()"] --> resp
        aexit["__aexit__()"] --> close["close()"]
    end

    classDef default fill:#fff,stroke:#333,stroke-width:2px;
```
Sources: [src/agentscope/asr/_asr_base.py:19-198]()

### 响应与模型卡片

*   `ASRResponse`：一种数据结构，包装转写后的文本块（`TextBlock`）、唯一标识符、时间戳、响应类型（`asr`）、元数据以及完成标志（`is_last`）[src/agentscope/asr/_asr_response.py:13-35]()。
*   `ASRModelCard`：一个 Pydantic 模型，解析 YAML 文件以暴露元数据，例如模型名称、标签、输入媒体类型（`input_types`）、输出类型（`output_types`）、实时支持标志以及提供方专属的参数模式 [src/agentscope/asr/_asr_model_card.py:10-63]()。

```mermaid
graph TD
    subgraph "Natural_Language_To_Code_Entity_Space"
        NL_YAML["ASR_Model_Configuration_YAML"] -->|Parsed by| Code_Card["ASRModelCard.from_yaml()"]
        NL_Audio["Raw_Audio_Stream_Bytes"] -->|Processed by| Code_Model["ASRModelBase.transcribe()"]
        NL_Transcript["Transcribed_Text_Result"] -->|Wrapped in| Code_Resp["ASRResponse"]
    end

    classDef default fill:#fff,stroke:#333,stroke-width:2px;
```
Sources: [src/agentscope/asr/_asr_model_card.py:48-63](), [src/agentscope/asr/_asr_base.py:51-133](), [src/agentscope/asr/_asr_response.py:13-35]()

---

## 2. OpenAI ASR 实现

OpenAI 集成通过 `OpenAIASRModel` 实现，它把 AgentScope 的 ASR 接口桥接到 OpenAI 的 Audio Transcriptions API [src/agentscope/asr/_openai/_model.py:14-72]()。

### OpenAIASRModel 架构

*   **参数**：通过 `OpenAIASRModel.Parameters` 定义配置选项，接受可选的 ISO-639-1 语言代码以及提示词引导 [src/agentscope/asr/_openai/_model.py:17-28]()。
*   **客户端初始化**：实例化一个 `openai.AsyncClient`，使用从 `OpenAICredential` 中取得的 API 密钥、组织 ID 和自定义 base URL [src/agentscope/asr/_openai/_model.py:35-50]()。
*   **转写工作流**：`transcribe()` 方法校验输入缓冲区与文件名，编译提供方选项，并查询 `client.audio.transcriptions.create()`，返回一个包含 `TextBlock` 的 `ASRResponse` [src/agentscope/asr/_openai/_model.py:51-72]()。

```mermaid
sequenceDiagram
    participant User as Agent / Caller
    participant Model as OpenAIASRModel
    participant API as openai.AsyncClient

    User->>Model: transcribe(audio, filename, **kwargs)
    Model->>Model: Validate audio and filename are not empty
    Model->>Model: Compile parameters & user options
    Model->>API: client.audio.transcriptions.create(file, model, response_format)
    API-->>Model: TranscriptionResult (text)
    Model-->>User: ASRResponse(content=TextBlock(text))
```
Sources: [src/agentscope/asr/_openai/_model.py:51-72]()

### 模型卡片 YAML 定义

OpenAI 转写模型由存储在提供方模型注册目录下的配置文件定义：
*   `gpt-4o-transcribe.yaml`：声明支持标准音频格式（`audio/flac`、`audio/mpeg`、`audio/mp4`、`audio/ogg`、`audio/wav`、`audio/webm`）[src/agentscope/asr/_openai/_models/gpt-4o-transcribe.yaml:1-9]()。
*   `gpt-4o-mini-transcribe.yaml`：轻量级对应版本，具有相同的媒体类型约束 [src/agentscope/asr/_openai/_models/gpt-4o-mini-transcribe.yaml:1-9]()。

Sources: [src/agentscope/asr/_openai/_models/gpt-4o-transcribe.yaml:1-9](), [src/agentscope/asr/_openai/_models/gpt-4o-mini-transcribe.yaml:1-9]()

---

## 3. 凭据集成

身份验证与实例化通过 `OpenAICredential` [src/agentscope/credential/_openai.py:17-90]() 及其基类 `CredentialBase` [src/agentscope/credential/_base.py:18-145]() 接入 AgentScope 的凭据框架。

*   `OpenAICredential.get_asr_model_classes()` 返回一个包含 `OpenAIASRModel` 的列表 [src/agentscope/credential/_openai.py:79-84]()。
*   `CredentialBase.list_asr_models()` 遍历已注册的 ASR 类，并聚合它们各自的 `ASRModelCard` 条目 [src/agentscope/credential/_base.py:80-86]()。

```mermaid
graph TD
    subgraph "Credential_To_ASR_Code_Mapping"
        Cred["OpenAICredential"] -->|get_asr_model_classes()| ModelClass["OpenAIASRModel"]
        ModelClass -->|list_models()| Card["ASRModelCard"]
        Card -->|from_yaml()| YAML["gpt-4o-transcribe.yaml"]
    end

    classDef default fill:#fff,stroke:#333,stroke-width:2px;
```
Sources: [src/agentscope/credential/_openai.py:79-84](), [src/agentscope/credential/_base.py:80-86](), [src/agentscope/asr/_asr_base.py:160-198]()

---

---

<!-- 4 -->
# 4 工具系统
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

---

<!-- 4.1 -->
# 4.1 工具包核心架构
目的：Toolkit 类、RegisteredTool、get_tool_schemas()、call_tool()、ToolGroup 激活、JSON 修复以及流式执行流水线。

本页介绍 AgentScope 中 `Toolkit` 类的架构，它是工具函数、MCP 客户端和智能体技能的中心注册表与执行引擎。Toolkit 负责工具注册、JSON schema 生成、统一流式执行、schema 引导的 JSON 参数修复，以及动态工具分组激活。

关于注册和执行具体工具的信息，请参阅 [4.2 工具注册与适配器]()。关于 MCP 客户端集成，请参阅 [4.4 MCP 集成]()。

---

## 概述

`Toolkit` 类 [src/agentscope/tool/_toolkit.py:66-86]() 是管理工具函数、MCP 客户端和智能体技能的核心模块。它提供以下方面的统一接口：

- **统一注册表**：管理 `ToolBase` 对象、`MCPClient` 实例和 `Skill` 对象，并将它们组织到分组中 [src/agentscope/tool/_toolkit.py:127-134]()。
- **JSON Schema 生成**：自动从文档字符串解析 schema，并合并动态的 Pydantic 模型扩展 [src/agentscope/tool/_types.py:56-153]()。
- **动态分组管理**：支持在运行时激活/停用工具分组，让智能体可以通过诸如 `ResetTools` 之类的元工具管理自身的工具上下文空间 [src/agentscope/tool/_toolkit.py:156-163]()。
- **统一执行流水线**：通过统一的异步/同步流水线执行工具，支持流式 `ToolChunk` 对象以及最终 `ToolResponse` 的组装 [src/agentscope/tool/_toolkit.py:1-695]()（另见 [src/agentscope/tool/_response.py:28-170]()）。
- **Schema 引导的 JSON 参数修复**：使用 `_json_loads_with_repair` 稳健地解析并修复格式错误或类型不匹配的工具参数 [src/agentscope/tool/_toolkit.py:26-26]()。

Sources: [src/agentscope/tool/_toolkit.py:66-163](), [src/agentscope/tool/_types.py:56-153]()

---

## 核心类结构

### Toolkit、ToolGroup 与 RegisteredTool

`Toolkit` 维护一个 `ToolGroup` 对象列表 [src/agentscope/tool/_toolkit.py:127-134]()。每个分组包含的工具会被包装为 `RegisteredTool` 数据类，以便进行 schema 管理和执行 [src/agentscope/tool/_types.py:25-42]()。

Title: "Toolkit Architecture Diagram"
```mermaid
classDiagram
    class Toolkit["Toolkit"] {
        +list[ToolGroup] tool_groups
        +RegisteredTool builtin_meta_tool
        +RegisteredTool builtin_skill_viewer
        +get_tool_schemas(groups)
        +call_tool(tool_call, state)
    }
    
    class ToolGroup["ToolGroup"] {
        +str name
        +str description
        +str instructions
        +list[ToolBase] tools
        +list[MCPClient] mcps
        +list[Skill] skills
    }
    
    class RegisteredTool["RegisteredTool"] {
        +ToolBase tool
        +Type[BaseModel] extended_model
        +str group
        +str original_name
        +get_tool_schema()
    }
    
    class ToolBase["ToolBase"] {
        <<interface>>
        +str name
        +str description
        +dict input_schema
        +check_permissions()
        +call()
    }

    Toolkit "1" *-- "many" ToolGroup : "manages"
    ToolGroup "1" *-- "many" ToolBase : "contains"
    RegisteredTool "1" *-- "1" ToolBase : "wraps"
```

**关键实体：**

| 实体 | 作用 | 参考 |
|-----------|------|---------|
| `Toolkit` | 工具发现与执行的中心编排器。 | [src/agentscope/tool/_toolkit.py:66-86]() |
| `ToolGroup` | 用于组织工具、技能和 MCP 客户端的逻辑容器。 | [src/agentscope/tool/_toolkit.py:38-38](), [src/agentscope/tool/_tool_group.py:10-17]() |
| `RegisteredTool` | 用于执行和 schema 扩展的元数据包装器。 | [src/agentscope/tool/_types.py:25-42]() |
| `ToolBase` | 所有工具实现的抽象基类。 | [src/agentscope/tool/_base.py:1-50]() |

Sources: [src/agentscope/tool/_toolkit.py:66-170](), [src/agentscope/tool/_types.py:25-42](), [src/agentscope/tool/_tool_group.py:10-40]()

---

## 工具注册与 Schema 生成

### JSON Schema 提取

`Toolkit` 依赖 `ToolBase.input_schema`，它由 `FunctionTool` 或 `MCPTool` 之类的适配器生成。对于标准 Python 函数，schema 由类型提示和文档字符串推导而来。

- **移除 Title**：`_remove_title_field` 函数递归地移除生成 schema 中的 `title` 字段，以减少 LLM 的 token 噪声 [src/agentscope/tool/_utils.py:123-156]()。

### 通过 RegisteredTool 扩展 Schema

`RegisteredTool.get_tool_schema()` 方法允许动态修改工具的接口 [src/agentscope/tool/_types.py:56-153]()：
- **合并**：将原始函数 schema 与 `extended_model`（Pydantic `BaseModel`）合并。
- **冲突解决**：校验扩展字段不会与已有的函数参数冲突 [src/agentscope/tool/_types.py:98-104]()。
- **$defs 支持**：合并来自 `$defs` 的嵌套模型定义，以支持复杂对象输入，在合并过程中保留结构，同时检查定义冲突 [src/agentscope/tool/_types.py:118-151]()。

Sources: [src/agentscope/tool/_types.py:56-153](), [src/agentscope/tool/_toolkit.py:171-182]()

---

## 工具执行流水线与参数修复

### JSON 参数修复（`_json_loads_with_repair`）

当 LLM 生成流式或不完整的工具参数（例如在 `ToolCallBlock` 中）时，载荷可能不完整或存在类型不匹配。`_json_loads_with_repair` 函数会稳健地处理这种情况 [src/agentscope/_utils/_common.py:1-50]()：
- **标准解析**：尝试直接进行 JSON 解码，并带有回退修复策略。
- **修复工具**：借助 schema 引导，尽力修正类型和语法。
- **错误处理**：如果无法恢复，则抛出带有详细错误信息的解析异常，以引导智能体进行自我纠正。

### 统一的异步/同步流式执行

`Toolkit.call_tool` 方法为执行任意工具提供统一入口，它会校验可用性，并通过 `ToolChunk` 和 `ToolResponse` 处理流 [src/agentscope/tool/_response.py:28-170]()。

Title: "Unified Tool Execution Data Flow"
```mermaid
flowchart TB
    subgraph "NaturalLanguageSpace"
        Input["ToolCallBlock<br/>(UserPrompt / LLMGeneration)"]
    end

    subgraph "ToolkitOrchestration"
        Parse["_json_loads_with_repair<br/>(src/agentscope/_utils/_common.py)"]
        Lookup["Toolkit.check_tool_available<br/>(src/agentscope/tool/_toolkit.py)"]
    end

    subgraph "CodeEntitySpace"
        Perm["ToolBase.check_permissions<br/>(src/agentscope/tool/_base.py)"]
        Exec["ExecuteToolEntity<br/>(Sync/Async Call & Generators)"]
        Wrap["ToolResponse & ToolChunk<br/>(src/agentscope/tool/_response.py)"]
    end

    Input --> Parse
    Parse --> Lookup
    Lookup -->|"Found & Active"| Perm
    Perm -->|"Decision: ALLOW"| Exec
    Exec --> Wrap
```

**执行步骤：**
1. **可用性检查**：通过内部检查确认工具存在，且其所在分组当前已在 `AgentState.tool_context.activated_groups` 中激活 [src/agentscope/tool/_toolkit.py:66-182]()。
2. **参数修复**：针对工具的输入 schema，使用 `_json_loads_with_repair()` 解析并修复工具参数 [src/agentscope/tool/_toolkit.py:26-26]()。
3. **权限评估**：在执行前调用 `check_permissions` [src/agentscope/tool/_base.py:1-50]()。
4. **流式传输**：结果以 `ToolChunk` 对象的形式产出，并聚合为 `ToolResponse` [src/agentscope/tool/_response.py:28-170]()。

Sources: [src/agentscope/tool/_toolkit.py:66-182](), [src/agentscope/tool/_response.py:28-170]()

---

## 工具分组激活与技能

AgentScope 支持动态工具管理，智能体可以启用或禁用工具集合，以管理上下文窗口的效率。

### ToolGroup 激活逻辑
- **“basic”分组**：始终处于激活状态，默认包含在 schema 生成中 [src/agentscope/tool/_toolkit.py:127-134]()。
- **激活状态**：在工具调用和 schema 查询期间，会与 `AgentState.tool_context.activated_groups` 进行核对 [src/agentscope/tool/_toolkit.py:171-182]()。
- **元工具（`ResetTools`）**：一个内置元工具 [src/agentscope/tool/_toolkit.py:156-163]()，允许智能体修改自身的 `activated_groups` 列表。

### 技能集成
技能被视为一种专门化资源。虽然技能不能像工具那样被直接调用，但 `SkillViewer` 工具 [src/agentscope/tool/_toolkit.py:165-169]() 允许智能体读取完整的技能指令。

`Toolkit` 通过 `SkillLoaderBase` 的实现来管理技能，例如 `LocalSkillLoader` [src/agentscope/tool/_toolkit.py:24-24]()，后者会扫描目录以查找技能定义文件 [src/agentscope/tool/_toolkit.py:82-86]()。`Toolkit` 使用内置模板生成组合后的技能指令提示词 [src/agentscope/tool/_toolkit.py:51-63]()。

Title: "Skill and Group Mapping"
```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        UserReq["User Request"]
        SysPrompt["System Prompt Instructions"]
    end

    subgraph "ToolkitOrchestration"
        ToolkitInstance["Toolkit<br/>(src/agentscope/tool/_toolkit.py)"]
        TGInstance["ToolGroup<br/>(src/agentscope/tool/_tool_group.py)"]
    end

    subgraph "CodeEntitySpace"
        RTInstance["RegisteredTool<br/>(src/agentscope/tool/_types.py)"]
        TBInstance["ToolBase Implementation<br/>(e.g., Bash, Read)"]
        SKInstance["Skill<br/>(src/agentscope/skill/__init__.py)"]
        LSLInstance["LocalSkillLoader<br/>(src/agentscope/skill/_local_loader.py)"]
        RT_Meta["ResetTools<br/>(src/agentscope/tool/_builtin/_meta.py)"]
    end

    UserReq --> ToolkitInstance
    ToolkitInstance --> TGInstance
    TGInstance --> RTInstance
    RTInstance --> TBInstance
    TGInstance --> LSLInstance
    LSLInstance --> SKInstance
    ToolkitInstance --> RT_Meta
    SysPrompt -.->|Contains| ToolkitInstance
```

Sources: [src/agentscope/tool/_toolkit.py:51-169](), [src/agentscope/tool/_toolkit.py:257-308](), [src/agentscope/tool/_tool_group.py:10-108]()

---

---

<!-- 4.2 -->
# 4.2 工具注册与适配器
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

---

<!-- 4.3 -->
# 4.3 内置工具与技能
## 目的与范围

本页介绍 AgentScope 提供的内置工具、元工具、任务管理工具以及技能系统。内置工具是面向文件系统操作、shell 执行、用户交互和任务处理的原子函数，由 `BackendBase` 抽象 `[src/agentscope/tool/_builtin/_backend.py:138-147]()` 支撑，以支持本地执行、Docker 容器和 E2B 沙箱。技能系统使智能体能够从结构化文档和资源目录中动态发现并学习复杂流程，将原子工具能力与更高层次的执行策略衔接起来。

Sources: `[src/agentscope/tool/_toolkit.py:1-270]`, `[src/agentscope/tool/_builtin/_backend.py:138-147]()`

---

## 1. 内置文件系统与 Shell 工具

AgentScope 提供了一套稳健的内置工具，它们实现为 `ToolBase` 的子类，并通过 `Toolkit` 进行编排 `[src/agentscope/tool/_toolkit.py:66-86]()`。这些工具完全通过 `BackendBase` 抽象 `[src/agentscope/tool/_builtin/_backend.py:138-147]()` 与操作环境交互，从而确保本地执行（`LocalBackend`）、Docker（`DockerBackend`）和远程沙箱（`E2BBackend`）使用完全相同的代码路径 `[src/agentscope/tool/_builtin/_backend.py:22-32]()`。

| 工具类 | 用途 | 关键代码参考 |
| :--- | :--- | :--- |
| `Bash` | 执行 shell 命令 | `[src/agentscope/tool/_builtin/_bash.py:25-144]()` |
| `PowerShell` | 执行 PowerShell 命令 | `[src/agentscope/tool/__init__.py:12-12]()` |
| `Read` | 读取文件内容、图片和 PDF | `[src/agentscope/tool/_builtin/_read.py:82-172]()` |
| `Write` | 创建或覆盖文件 | `[src/agentscope/tool/_builtin/_write.py:26-101]()` |
| `Edit` | 定向字符串替换 | `[src/agentscope/tool/_builtin/_edit.py:25-122]()` |
| `Grep` | 搜索文件内容（`ripgrep`） | `[src/agentscope/tool/_builtin/_grep.py:39-179]()` |
| `Glob` | 通过模式匹配发现文件 | `[src/agentscope/tool/_builtin/_glob.py:45-124]()` |
| `AskUser` | 提示用户输入 / 澄清 | `[src/agentscope/tool/__init__.py:1-50]()` |

### 自然语言到代码实体的映射：工具架构

下图展示了自然语言表达的智能体意图如何映射到工具与后端执行子系统中的具体代码实体。

Title: "Tool Execution Architecture"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        AgentIntent["Agent Intent / Command"]
    end

    subgraph "CodeEntitySpace"
        ToolBaseClass["ToolBase"]
        BashTool["Bash"]
        ReadTool["Read"]
        WriteTool["Write"]
        EditTool["Edit"]
        GrepTool["Grep"]
        GlobTool["Glob"]
        BackendBaseClass["BackendBase"]
        LocalBackendClass["LocalBackend"]
    end

    AgentIntent --> ToolBaseClass
    ToolBaseClass --> BashTool
    ToolBaseClass --> ReadTool
    ToolBaseClass --> WriteTool
    ToolBaseClass --> EditTool
    ToolBaseClass --> GrepTool
    ToolBaseClass --> GlobTool
    
    BashTool --> BackendBaseClass
    ReadTool --> BackendBaseClass
    WriteTool --> BackendBaseClass
    EditTool --> BackendBaseClass
    GrepTool --> BackendBaseClass
    GlobTool --> BackendBaseClass
    
    BackendBaseClass --> LocalBackendClass
```
Sources: `[src/agentscope/tool/_builtin/_bash.py:25-144]()`, `[src/agentscope/tool/_builtin/_read.py:82-172]()`, `[src/agentscope/tool/_builtin/_backend.py:138-176]()`

### Shell 执行与安全（`Bash` 和 `PowerShell`）
`Bash` 工具以可配置的超时和工作目录（`cwd`）执行 shell 命令 `[src/agentscope/tool/_builtin/_bash.py:101-144]`, `[tests/builtin_bash_test.py:48-77]()`。它依赖 `BashCommandParser` `[src/agentscope/tool/_builtin/_bash_parser.py:7-7]()`，使用 `tree-sitter-bash` 对 shell 命令进行静态分析 `[src/agentscope/tool/_builtin/_bash_parser.py:18-19]()`。它会检测危险的节点类型，并将命令前缀与 `PermissionRule` 定义进行匹配 `[src/agentscope/tool/_builtin/_bash_parser.py:14-30]`，在遇到敏感模式时提出 `PermissionBehavior.ASK` 决策 `[src/agentscope/tool/_builtin/_bash.py:13-19]`, `[tests/builtin_bash_test.py:143-151]()`。`BashCommandParser` 的 `extract_command_prefixes` 方法 `[tests/permission_bash_parser_test.py:34-35]()` 对权限评估至关重要，它能在复合表达式（`&&`、`||`、`;`、`|`）中识别基础命令和参数 `[tests/permission_bash_parser_test.py:82-150]()`。

Sources: `[src/agentscope/tool/_builtin/_bash.py:25-144]()`, `[tests/builtin_bash_test.py:48-151]()`, `[src/agentscope/tool/_builtin/_backend.py:138-176]()`, `[src/agentscope/tool/_builtin/_bash_parser.py:7-30]()`, `[tests/permission_bash_parser_test.py:34-150]()`

### 文件访问、缓存与状态注入
诸如 `Read`、`Write` 和 `Edit` 之类的工具设置 `is_state_injected: bool = True` `[src/agentscope/tool/_builtin/_read.py:129-129]`, `[src/agentscope/tool/_builtin/_edit.py:85-85]`, `[src/agentscope/tool/_builtin/_write.py:63-63]`，从而获得对 `AgentState` 及其 `ToolContext` 的直接访问权 `[src/agentscope/state/_state.py:32-40]()`。

- **读取文件缓存**：`Read` 工具将文件内容缓存到 `ToolContext.read_file_cache` 中 `[src/agentscope/state/_state.py:39-40]()`，并由 `max_cache_files` 和 `max_cache_bytes` 控制 LRU 淘汰 `[src/agentscope/state/_state.py:35-38]()`。缓存有效性会根据文件修改时间（`mtime`）进行校验 `[src/agentscope/state/_state.py:56-83]()`。`Read` 工具还支持为文本文件指定行偏移量和行数限制 `[src/agentscope/tool/_builtin/_read.py:60-72]()`，以及为 PDF 文件指定页码范围 `[src/agentscope/tool/_builtin/_read.py:73-79]()`。如果模型支持该媒体类型，它可以将图片文件作为 `DataBlock` 对象返回 `[src/agentscope/tool/_builtin/_read.py:103-109]`, `[src/agentscope/tool/_builtin/_read.py:147-158]()`。
- **覆盖与编辑防护**：`Write` 和 `Edit` 工具强制要求，在修改之前必须先将已存在的文件读入缓存 `[src/agentscope/tool/_builtin/_edit.py:34-36]`, `[src/agentscope/tool/_builtin/_write.py:37-37]()`。`Edit` 工具执行精确的字符串替换，并可选启用 `replace_all` `[src/agentscope/tool/_builtin/_edit.py:69-77]()`。`Write` 和 `Edit` 都包含对“危险文件”和“危险目录”的检查 `[src/agentscope/tool/_builtin/_write.py:66-68]`, `[src/agentscope/tool/_builtin/_edit.py:89-91]()`，这些情况需要用户显式确认 `[src/agentscope/tool/_builtin/_write.py:133-140]`, `[src/agentscope/tool/_builtin/_edit.py:155-162]()`。
- **Glob 与 Grep**：`Glob` 通过 `head_limit` 和 `offset` 支持分页 `[src/agentscope/tool/_builtin/_glob.py:63-91]`, `[tests/builtin_glob_test.py:158-190]()`，而 `Grep` 则跨后端通过 `exec_shell` 调用 `ripgrep`，支持正则表达式、上下文行（`-A`、`-B`、`-C`）以及输出模式 `[src/agentscope/tool/_builtin/_grep.py:39-179]()`。`Grep` 还能正确处理以短横线开头的路径，避免将其误判为 `ripgrep` 选项 `[tests/builtin_grep_test.py:99-157]()`。

Sources: `[src/agentscope/tool/_toolkit.py:66-86]()`, `[src/agentscope/tool/_builtin/_backend.py:138-176]()`, `[src/agentscope/tool/_builtin/_read.py:82-172]()`, `[src/agentscope/tool/_builtin/_write.py:26-101]()`, `[src/agentscope/tool/_builtin/_edit.py:25-122]()`, `[src/agentscope/tool/_builtin/_grep.py:39-179]()`, `[src/agentscope/tool/_builtin/_glob.py:45-124]()`, `[tests/builtin_glob_test.py:158-190]()`, `[tests/builtin_grep_test.py:99-157]()`

---

## 2. 元工具（`ResetTools` 与 `SkillViewer`）

元工具允许智能体无需退出 ReAct 循环即可动态管理自身的执行环境、已装备的工具和技能。

- **`ResetTools`**：允许智能体自行管理已装备的工具分组 `[src/agentscope/tool/_builtin/_meta.py:21-23]()`。它会根据可用的工具分组动态构建输入 schema `[src/agentscope/tool/_builtin/_meta.py:60-77]()`，并在执行时更新 `AgentState.tool_context.activated_groups` `[src/agentscope/tool/_builtin/_meta.py:142-143]()`。
- **`SkillViewer`**：由 `Toolkit` 注册的元工具 `[src/agentscope/tool/_toolkit.py:165-169]()`，用于获取并渲染特定技能的完整指令和资源路径 `[src/agentscope/tool/_builtin/_skill.py:12-12]()`。

Sources: `[src/agentscope/tool/_toolkit.py:165-169]()`, `[src/agentscope/tool/_builtin/_skill.py:12-12]()`

---

## 3. 任务管理与调度工具

AgentScope 提供任务和调度管理工具，用于处理智能体团队和多轮工作流中的异步操作与后台执行。

- **任务工具（`TaskCreate`、`TaskList`、`TaskUpdate`、`TaskGet`）**：提供用于创建、查询和更新异步后台任务以及卸载工作负载的编程接口 `[src/agentscope/tool/__init__.py:27-32]()`。`TaskUpdate` `[src/agentscope/tool/_task/_update_task.py:54-133]()` 会强制实施状态转换（`pending` $\to$ `in_progress` $\to$ `completed` 或 `deleted`）以及针对 `AgentState.tasks_context` 的任务依赖映射 `[src/agentscope/tool/_task/_update_task.py:135-171]()`。
- **调度工具**：允许智能体建立和管理基于定时或 cron 的智能体触发器，其底层由服务层的调度基础设施支撑。

Sources: `[src/agentscope/tool/__init__.py:27-32]()`, `[src/agentscope/tool/_task/_update_task.py:54-171]()`

---

## 4. 智能体技能系统

技能系统在原子工具执行与更高层次的工作流之间架起桥梁。`Skill` 封装了元数据（`name`、`description`）和 markdown 指令，通常从包含 `SKILL.md` 文件的目录中加载 `[src/agentscope/tool/_toolkit.py:24-24]`, `[tests/toolkit_skill_test.py:48-58]()`。

### 自然语言到代码实体的映射：技能子系统

下图将自然语言能力映射到技能子系统中的具体代码实体和文件系统产物。

Title: "Skill Subsystem Code Mapping"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        AgentCapability["Agent Capability"]
    end

    subgraph "CodeEntitySpace"
        SkillDataclass["Skill"]
        LocalSkillLoader["LocalSkillLoader"]
        ToolkitClass["Toolkit"]
        SkillViewerTool["SkillViewer"]
    end

    subgraph "FilesystemSpace"
        SkillDirectory["Skill Directory"]
        SKILLmdFile["SKILL.md File"]
    end

    AgentCapability --> SkillDataclass
    SkillDataclass --> LocalSkillLoader
    LocalSkillLoader -->|"scans"| SkillDirectory
    SkillDirectory -->|"contains"| SKILLmdFile
    ToolkitClass -->|"uses"| LocalSkillLoader
    ToolkitClass -->|"registers"| SkillViewerTool
    SkillViewerTool -->|"reads"| SkillDataclass
```
Sources: `[src/agentscope/tool/_toolkit.py:88-170]`, `[src/agentscope/tool/_toolkit.py:165-170]`, `[src/agentscope/skill/_local_loader.py:1-20]()`

### 技能定义（`SKILL.md`）
技能使用 Markdown 文件编写，并通过 YAML frontmatter 进行元数据配置：

```markdown
---
name: data_cleaner
description: Cleans CSV files using pandas scripts in this directory.
---
# Data Cleaner Instructions
1. Use `Read` to check the CSV header.
2. Run `python clean.py` located in this skill directory.
```

`LocalSkillLoader` 解析 YAML frontmatter 以提取元数据，同时保留 markdown 正文，供 `SkillViewer` 检索 `[src/agentscope/skill/_local_loader.py:1-20]`, `[tests/skill_loader_test.py:24-36]()`。它能安全地处理 UTF-8 BOM 编码，以避免在 Windows 平台上出现 frontmatter 解析错误 `[tests/skill_loader_test.py:92-130]()`。

Sources: `[src/agentscope/skill/_local_loader.py:1-20]()`, `[tests/skill_loader_test.py:24-130]()`

### 技能发现与执行流程

`Toolkit` 聚合已加载的技能，并使用 `get_skill_instructions()` 将摘要注入智能体的系统提示词 `[src/agentscope/tool/_toolkit.py:51-63]`, `[src/agentscope/tool/_toolkit.py:236-258]()`。

Title: "Skill Discovery and Execution Sequence"
```mermaid
sequenceDiagram
    participant Agent as "AgentLLM"
    participant TK as "Toolkit"
    participant SV as "SkillViewer"
    participant SK as "SkillObject"

    Note over Agent, SK: "1. Discovery Phase"
    TK->>Agent: "SystemPrompt: Available Skills List"
    
    Note over Agent, SK: "2. Retrieval Phase"
    Agent->>TK: "call_tool('SkillViewer', skill='data_cleaner')"
    TK->>SV: "call(skill='data_cleaner', _agent_state=state)"
    SV->>SK: "Fetch markdown instructions"
    SK-->>Agent: "Full Instructions & Resource Paths"
    
    Note over Agent, SK: "3. Execution Phase"
    Agent->>Agent: "Execute workflow via Bash/Read/Write tools"
```
Sources: `[src/agentscope/tool/_toolkit.py:51-63]`, `[src/agentscope/tool/_toolkit.py:165-170]`, `[src/agentscope/tool/_builtin/_skill.py:12-12]()`

### 技能加载与管理
- **初始化**：`Toolkit` 接受 `skills_or_loaders`，它可以是路径字符串（由 `LocalSkillLoader` 自动包装）、`Skill` 实例或自定义加载器 `[src/agentscope/tool/_toolkit.py:90-97]()`。
- **过滤**：技能会依据 `activated_groups` 进行过滤，确保只有与已激活工具分组关联的技能才会暴露给智能体 `[src/agentscope/tool/_toolkit.py:246-251]`, `[src/agentscope/tool/_tool_group.py:29-29]()`。
- **提示词渲染**：Jinja2 模板（`skill_instruction_template`）将可用技能格式化到系统提示词中，指示模型通过 `SkillViewer` 查看详细流程，而不是将技能视为可直接执行的工具 `[src/agentscope/tool/_toolkit.py:51-63]()`。

Sources: `[src/agentscope/tool/_toolkit.py:51-170]`, `[src/agentscope/tool/_toolkit.py:236-258]`, `[src/agentscope/skill/_local_loader.py:1-20]()`

---

---

<!-- 4.4 -->
# 4.4 MCP 集成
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

---

<!-- 5 -->
# 5 工作区系统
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

---

<!-- 5.1 -->
# 5.1 WorkspaceBase 与 LocalWorkspace
工作区为智能体提供沙箱化执行环境，管理工具、技能等资源，以及用于已卸载上下文和工具结果的持久化存储 [src/agentscope/workspace/_base.py:5-10]()。`WorkspaceBase` 抽象基类定义了统一的生命周期与发现接口 [src/agentscope/workspace/_base.py:14-26]()，而 `LocalWorkspace` 在主机本地文件系统上实现该契约 [src/agentscope/workspace/_local_workspace.py:65-74]()。

来源：[src/agentscope/workspace/_base.py:5-26]()，[src/agentscope/workspace/_local_workspace.py:65-74]()

## WorkspaceBase 接口

`WorkspaceBase` 是抽象基类，定义了所有工作区后端的契约，包括本地环境和沙箱化环境 [src/agentscope/workspace/_base.py:14-26]()。它管理诸如 `workspace_id` 和 `is_alive` 生命周期标志之类的属性。

### 生命周期管理
工作区遵循严格的生命周期，以确保资源（例如 MCP 连接或容器化环境）被正确供应和释放。

| 方法 | 说明 |
| :--- | :--- |
| `initialize()` | 供应资源、恢复 MCP 声明并播种初始技能 [src/agentscope/workspace/_base.py:177-190]()。 |
| `close()` | 释放所有资源和活动连接 [src/agentscope/workspace/_sandboxed_base.py:159-164]()。 |
| `reset()` | 清除每个会话的状态，并将工作区恢复到空状态。 |
| `__aenter__` / `__aexit__` | 提供异步上下文管理器支持，自动调用 `initialize` 和 `close`。 |

### 发现与卸载
`Agent` 类和应用层通过若干关键的发现与持久化方法使用工作区：
*   **发现**：`list_tools()`、`list_mcps()` 和 `list_skills()` 允许智能体检查其在沙箱内的能力 [src/agentscope/workspace/_base.py:22-28]()。
*   **持久化**：`offload_context()` 和 `offload_tool_result()` 将大型或多模态数据从主对话历史移出，存放到工作区存储中 [src/agentscope/workspace/_base.py:9-10]()。

来源：[src/agentscope/workspace/_base.py:5-28]()，[src/agentscope/workspace/_sandboxed_base.py:159-164]()

## LocalWorkspace 实现与文件系统布局

`LocalWorkspace` 使用本地文件系统实现工作区接口，将文件组织到结构化目录布局中，并为 MCP 客户端和技能管理持久状态 [src/agentscope/workspace/_local_workspace.py:65-74]()。

### 文件系统布局
初始化时，`LocalWorkspace` 在其 `workdir` 内创建并管理以下目录结构 [src/agentscope/workspace/_local_workspace.py:67-74]()：

```text
{workdir}/
├── .mcp          # JSON array of persisted MCPClient configurations
├── data/         # Offloaded multimodal files (images, audio, etc.)
├── skills/       # .seed template, plus one partition per agent
│   ├── .seed     # Template directory for equipping new partitions
│   └── {agent}/  # Partitioned skill storage per agent
└── sessions/     # Per-session context.jsonl and tool-result files
```

### 工具列表
`LocalWorkspace.list_tools()` 提供核心文件系统和 shell 工具。它根据操作系统动态选择 shell：Windows（`nt`）使用 `PowerShell`，POSIX 系统使用 `Bash` [src/agentscope/workspace/_local_workspace.py:150-153]()。标准工具集包括 `Edit`、`Glob`、`Grep`、`Read` 和 `Write`，它们全部绑定到 `LocalBackend` [src/agentscope/workspace/_local_workspace.py:155-162]()。

### 工作区实体映射

下图将自然语言空间（例如技能 Markdown frontmatter 和提示文本）连接到代码实体空间和文件系统空间。

**工作区实体映射**
```mermaid
graph TD
    subgraph NaturalLanguageSpace
        NL1["SKILL.md (YAML Frontmatter)"]
        NL2["System Prompt Instructions"]
    end

    subgraph CodeEntitySpace
        CE1["LocalWorkspace"]
        CE2["MCPClient"]
        CE3["Skill"]
        CE4["offload_context()"]
        CE5["LocalBackend"]
    end

    subgraph FilesystemSpace
        FS1["/data/"]
        FS2["/sessions/{id}/context.jsonl"]
        FS3["/skills/{partition}/"]
        FS4[".mcp"]
    end

    NL1 -->|"Parsed by"| CE3
    CE3 -->|"Stored in"| FS3
    CE1 -->|"manages"| CE2
    CE1 -->|"manages"| CE3
    CE1 -->|"uses"| CE5
    CE2 -->|"persisted in"| FS4
    CE4 -->|"writes JSONL"| FS2
    CE4 -->|"extracts Base64 to"| FS1
    NL2 -->|"injected by"| CE1
```

来源：[src/agentscope/workspace/_local_workspace.py:65-162]()，[src/agentscope/workspace/_base.py:50-60]()

## 技能索引与管理

`LocalWorkspace` 使用由 `_SkillsFile` 建模的 `.skills` 索引文件跟踪已安装技能的状态 [src/agentscope/workspace/_local_workspace.py:38-45]()。它记录每个技能 `SKILL.md` 内容的 SHA-256 哈希 [src/agentscope/workspace/_local_workspace.py:29-36]() 以及目录的修改时间（`mtime`）[src/agentscope/workspace/_local_workspace.py:40-42]()，以支持初始化期间的快速变更检测。技能按智能体分区存储在 `skills/` 下，以防止智能体之间的编辑干扰 [src/agentscope/workspace/_base.py:50-55]()。

`_sanitize_dir_name` 函数 [src/agentscope/workspace/_local_workspace.py:47-62]() 确保来自 `SKILL.md` frontmatter 的技能名称被转换为安全的目录名，允许 ASCII 字母、数字、CJK 统一表意文字、连字符和下划线，并将其他字符替换为 `_`。这避免了文件系统路径中无效字符带来的问题 [src/agentscope/workspace/_local_workspace.py:47-62]()。

来源：[src/agentscope/workspace/_local_workspace.py:29-62]()，[src/agentscope/workspace/_base.py:50-55]()

## 系统提示指令与初始化

工作区通过 `self.instructions` 将指令注入智能体的系统提示，该属性格式化配置的 `workdir` 和后端类型 [src/agentscope/workspace/_local_workspace.py:121-125]()。这些指令为智能体提供有关文件系统使用、项目组织和工具调用的指南。默认指令由 `DEFAULT_WORKSPACE_INSTRUCTIONS` 定义 [src/agentscope/workspace/_local_workspace.py:15]()。

### 自然语言到代码实体的桥梁：指令与初始化

第二个架构桥梁展示了自然语言系统指令如何映射到跨代码实体的内部初始化流程。

**指令与初始化流程**
```mermaid
graph TD
    subgraph NaturalLanguageSpace
        NL_INST["DEFAULT_WORKSPACE_INSTRUCTIONS"]
        NL_PROMPT["Agent System Prompt"]
    end

    subgraph CodeEntitySpace
        CE_WS["WorkspaceBase"]
        CE_LW["LocalWorkspace"]
        CE_INIT["initialize()"]
        CE_MCP["_restore_mcp_specs()"]
    end

    subgraph FilesystemSpace
        FS_DIR["workdir root"]
        FS_MCP[".mcp file"]
    end

    NL_INST -->|"Formats workdir/backend"| CE_LW
    CE_LW -->|"Injected as"| NL_PROMPT
    CE_LW -->|"Extends"| CE_WS
    CE_LW -->|"Calls"| CE_INIT
    CE_INIT -->|"Creates"| FS_DIR
    CE_INIT -->|"Invokes"| CE_MCP
    CE_MCP -->|"Reads"| FS_MCP
```

**LocalWorkspace 初始化时序**
```mermaid
sequenceDiagram
    participant A as "Agent"
    participant LW as "LocalWorkspace"
    participant FS as "Filesystem"

    A->>LW: "initialize()"
    LW->>FS: "os.makedirs(workdir)"
    LW->>LW: "_restore_mcp_specs() from .mcp"
    LW->>LW: "_migrate_skill_layout()"
    LW->>LW: "_load_skills_file() for seed"
    LW->>LW: "Validate and hash skill_paths"
    LW->>LW: "Update .skills index"
    LW-->>A: "Ready"
```

来源：[src/agentscope/workspace/_local_workspace.py:15-15]()，[src/agentscope/workspace/_local_workspace.py:121-125]()，[src/agentscope/workspace/_local_workspace.py:164-190]()，[src/agentscope/workspace/_base.py:14-26]()

## 上下文卸载

`WorkspaceBase` 和 `LocalWorkspace` 处理消息历史的持久化，卸载大型对象和多模态负载 [src/agentscope/workspace/_base.py:5-10]()。

### 卸载流程
1.  **会话分区**：数据存储在 `sessions/{session_id}/` 下 [tests/workspace_local_test.py:198-201]()。
2.  **多模态提取**：如果消息包含带有 `Base64Source` 的 `DataBlock`，工作区会使用哈希生成唯一文件名，将二进制数据保存到 `data/` 目录，并将源转换为指向该文件的 `URLSource`。
3.  **JSONL 持久化**：修改后的消息追加到会话目录内的 `context.jsonl`。

来源：[src/agentscope/workspace/_base.py:5-10]()，[tests/workspace_local_test.py:198-201]()

---

---

<!-- 5.2 -->
# 5.2 Docker、E2B、K8s、Daytona、OpenSandbox、Bubblewrap 和 AppleContainer 工作区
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

---

<!-- 5.3 -->
# 5.3 工作区管理器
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

---

<!-- 6 -->
# 6 智能体服务（应用层）
智能体服务层提供了基于 FastAPI 的、可用于生产的多租户环境，用于部署智能体。它将框架从本地脚本执行模型转变为面向服务的架构，负责管理智能体的生命周期、持久化、后台执行以及通道集成 [src/agentscope/app/_app.py:113-140]()。

该服务围绕“服务-管理器”模式构建：**路由**负责处理 HTTP/SSE 通信，**服务**封装智能体装配与执行的业务逻辑（`ChatService` [src/agentscope/app/_service/_chat.py:140-195]()、`SessionService`、`WorkspaceService`），**管理器**负责处理有状态资源，例如会话、工作区和后台任务（`ChatRunRegistry`、`WorkspaceManagerBase`、`SchedulerManager`）[src/agentscope/app/_lifespan.py:38-103]()。

---

## 应用工厂与路由

应用通过 `create_app()` 工厂函数初始化 [src/agentscope/app/_app.py:113-140]()。该函数使用一整套内置路由（`agent_router`、`chat_router`、`session_router`、`credential_router`、`model_router`、`tts_model_router`、`schedule_router`、`knowledge_base_router`、`skill_router`、`mcp_router`、`hub_router`、`channel_router` 和 `workspace_router`）配置 `FastAPI` 实例 [src/agentscope/app/_app.py:17-35]()，并通过 `lifespan` 处理器管理应用生命周期 [src/agentscope/app/_lifespan.py:38-49]()。依赖注入由 `deps.py` 中的模块化辅助函数处理 [src/agentscope/app/deps.py:1-232]()。

**图：应用工厂初始化与代码实体**

```mermaid
graph TD
    subgraph "Natural Language Space: App Initialization"
        AppFactory["App Factory"] --> FastAPICore["FastAPI Server"]
        LifespanManager["Lifespan Manager"] --> ResourceStack["Async Exit Stack"]
    end

    subgraph "Code Entity Space: Implementation Modules"
        FastAPICore --> CreateApp["create_app in src/agentscope/app/_app.py:113-140"]
        ResourceStack --> LifespanFn["lifespan in src/agentscope/app/_lifespan.py:38-49"]
        CreateApp --> Routers["Built-in Routers in src/agentscope/app/_app.py:17-35"]
        CreateApp --> Deps["Dependency Injection in src/agentscope/app/deps.py:1-232"]
    end
```
来源：[src/agentscope/app/_app.py:17-140]()、[src/agentscope/app/_lifespan.py:38-49]()、[src/agentscope/app/deps.py:1-232]()

详情请参阅 [应用工厂与路由](#6.1)。

---

## 存储层与消息总线

存储层为多租户服务提供持久化骨干，定义了 `StorageBase` 抽象接口，用于对智能体、会话、凭据和调度进行 CRUD 操作。此外，`MessageBus` 充当实时传输层，处理事件扇出、分布式会话锁定和跨进程通信 [src/agentscope/app/_service/_chat.py:140-195]()。实现包括 `RedisStorage`、`AsyncSQLAlchemyStorage` 以及 `RedisMessageBus` / `InMemoryMessageBus` [src/agentscope/app/storage/__init__.py:86-140]()。

来源：[src/agentscope/app/_service/_chat.py:140-195]()、[src/agentscope/app/storage/__init__.py:86-140]()

详情请参阅 [存储层与消息总线](#6.2)。

---

## 会话管理与聊天执行

执行由 `ChatService` 协调 [src/agentscope/app/_service/_chat.py:140-195]()。与本地执行不同，服务层使用即发即忘（fire-and-forget）触发方式，同时事件通过 SSE 连接流式传输给客户端。系统在智能体构建期间装配 `InboxMiddleware`、`StateChangeMiddleware` 和 `ToolOffloadMiddleware` 等中间件 [src/agentscope/app/_service/_chat.py:45-51]()，而 `ChatRunRegistry` 按进程跟踪活动任务 [src/agentscope/app/_lifespan.py:84-89]()。

**图：聊天执行与会话管理**

```mermaid
graph TD
    subgraph "Natural Language Space: Chat Execution"
        ClientReq["Client Request"] --> ChatRouter["Chat Router Endpoint"]
        ChatRouter --> ChatServiceRun["Chat Service Execution"]
    end

    subgraph "Code Entity Space: Implementation Classes"
        ChatRouter --> ChatRouteImpl["chat_router in src/agentscope/app/_router/_chat.py"]
        ChatServiceRun --> ChatServiceClass["ChatService in src/agentscope/app/_service/_chat.py:140-195"]
        ChatServiceClass --> RunRegistry["ChatRunRegistry in src/agentscope/app/_lifespan.py:84-89"]
        ChatServiceClass --> MessageBusImpl["MessageBus in src/agentscope/app/message_bus.py"]
    end
```
来源：[src/agentscope/app/_service/_chat.py:45-195]()、[src/agentscope/app/_lifespan.py:84-89]()

详情请参阅 [会话管理与聊天执行](#6.3)。

---

## 调度器与计划任务

`SchedulerManager` 使用 `APScheduler` 管理基于 cron 的智能体触发器，使智能体能够执行自主操作 [src/agentscope/app/_lifespan.py:94-102]()。当调度触发时，它将 `HintBlock` 推送到目标会话的收件箱，并通过 `MessageBus` 将唤醒信号入队。调度以 `ScheduleRecord` 实例的形式持久化，并通过调度路由端点对外暴露 [src/agentscope/app/_lifespan.py:94-102]()。

来源：[src/agentscope/app/_lifespan.py:94-102]()

详情请参阅 [调度器与计划任务](#6.4)。

---

## 智能体团队

AgentScope 支持多智能体团队架构，其中 Leader 智能体可以使用 `SubAgentTemplate` 蓝图生成 Worker 智能体 [src/agentscope/app/_types.py:114-181]()。团队管理由 `TeamCreate`、`AgentCreate`、`AgentInvite`、`TeamSay` 和 `TeamDelete` 等工具驱动。成员通过 `TeamSay` 通信，消息经由 `MessageBus` 路由到目标收件箱 [src/agentscope/app/_service/_chat.py:140-195]()。

来源：[src/agentscope/app/_types.py:114-181]()、[src/agentscope/app/_service/_chat.py:140-195]()

详情请参阅 [智能体团队](#6.5)。

---

## Hub 系统

Hub 系统允许用户从远程注册表浏览 Skill 和 MCP 服务器等资源，并将其安装到本地工作区。它定义了抽象接口（`HubBase`、`MCPHubBase`、`SkillHubBase`）[src/agentscope/app/_app.py:13]()，以及由 `hub_router` 端点和 MCP 渲染服务支持的具体客户端 [src/agentscope/app/_app.py:23]()。

来源：[src/agentscope/app/_app.py:13-23]()

详情请参阅 [Hub 系统](#6.6)。

---

## 通道系统

通道系统将 AgentScope 智能体连接到飞书、Discord 和钉钉等外部即时通讯平台。无状态的 `ChannelGateway` 负责编排事件，`ChannelService` 负责管理 CRUD 操作 [src/agentscope/app/_lifespan.py:139-143]()，`ChannelLifecycleDispatcher` 负责将运行中的实例与存储同步 [src/agentscope/app/_lifespan.py:153-163]()。

来源：[src/agentscope/app/_lifespan.py:139-163]()

详情请参阅 [通道系统](#6.7)。

---

## 资源访问策略

资源访问子系统管理凭据、智能体和知识库的多租户共享 [src/agentscope/app/_lifespan.py:108-112]()。`ResourceAccessService` 将按所有者范围限定的存储读取与 `DenyAllResourceAccessPolicy` 等注入策略相结合 [src/agentscope/app/_app.py:12]()，确保在智能体装配期间跨租户的安全解析。

来源：[src/agentscope/app/_app.py:12]()、[src/agentscope/app/_lifespan.py:108-112]()

详情请参阅 [资源访问策略](#6.8)。

---

---

<!-- 6.1 -->
# 6.1 应用工厂与路由
本页介绍 AgentScope 2.0 应用层，其核心是 `create_app()` 工厂函数 [src/agentscope/app/_app.py:113-140]()。文中详细说明基于 FastAPI 的多租户智能体服务架构，包括所有内置路由、通过 `AsyncExitStack` 进行的生命周期管理 [src/agentscope/app/_lifespan.py:37-49]()、通过 `deps.py` 实现的依赖注入、通过 `MessageBus` 实现的实时传输、协议中间件（`ag-ui`）以及扩展工厂。

---

## 概述与系统架构

AgentScope 2.0 提供基于 FastAPI 的、可用于生产的多租户智能体服务。该架构将 HTTP 路由层与智能体执行（`ChatService`）[src/agentscope/app/_service/_chat.py:140-153]()、实时传输（`MessageBus`）以及持久化后端（`StorageBase`）清晰分离。

### 关键组件

- **`create_app()`**：用于配置和实例化 FastAPI 应用的核心工厂函数，将全局状态装配到 `app.state` 中 [src/agentscope/app/_app.py:113-140]()。
- **`lifespan`**：一个使用 `AsyncExitStack` 的异步上下文管理器，用于管理存储、消息总线、工作区、Hub、Worker 和调度器的启动与关闭顺序 [src/agentscope/app/_lifespan.py:37-103]()。
- **`ChatService`**：聊天运行的单一事实来源，封装智能体装配、持久化和中间件装配 [src/agentscope/app/_service/_chat.py:140-153]()。
- **`deps.py`**：一套完整的 FastAPI 依赖注入函数集合（`get_storage`、`get_message_bus`、`get_chat_service` 等）[src/agentscope/app/deps.py:35-230]()。

**图：自然语言到代码实体映射：应用启动**
```mermaid
graph TD
    UserCode["UserCodeOrUvicorn"] -->|"Calls function"| CreateApp["create_app() [src/agentscope/app/_app.py:113]"]
    CreateApp -->|"Builds instance"| FastAPIApp["FastAPIAppInstance"]
    
    subgraph Code_Entity_Space
        FastAPIApp -->|"Stores in app.state"| Storage["StorageBase [src/agentscope/app/_app.py:114]"]
        FastAPIApp -->|"Stores in app.state"| MessageBus["MessageBus [src/agentscope/app/_app.py:115]"]
        FastAPIApp -->|"Stores in app.state"| WorkspaceManager["WorkspaceManagerBase [src/agentscope/app/_app.py:116]"]
        FastAPIApp -->|"Manages via AsyncExitStack"| Lifespan["lifespan() [src/agentscope/app/_lifespan.py:37]"]
        FastAPIApp -->|"Registers routers"| Routers["agent_router, chat_router, session_router, channel_router ... [src/agentscope/app/_app.py:17-35]"]
    end
```
来源：[src/agentscope/app/_app.py:113-140]()、[src/agentscope/app/_lifespan.py:37-67]()

---

## 应用工厂：`create_app()` 与应用状态

`create_app()` 函数实例化 FastAPI 应用，注册所有内置路由，挂载 ASGI 中间件，并配置路由与依赖注入器所需的 `app.state` 属性 [src/agentscope/app/_app.py:113-140]()。

### 配置参数与辅助函数

- **核心存储与总线**：`storage`（`StorageBase`）、`message_bus`（`MessageBus`）和 `workspace_manager`（`WorkspaceManagerBase`）[src/agentscope/app/_app.py:114-116]()。
- **知识库子系统**：`knowledge_base_manager`、`knowledge_parsers`、`knowledge_chunkers` 和 `blob_store` [src/agentscope/app/_app.py:117-120]()。
- **Hub 注册表**：`mcp_hubs` 和 `skill_hubs` 通过 `_index_hubs()` 建立索引，以保证 `hub_id` 值唯一 [src/agentscope/app/_app.py:61-87,122-123]()。
- **实时 ICE 服务器**：通过 `_load_realtime_ice_servers()` 从显式配置或 `AGENTSCOPE_REALTIME_ICE_SERVERS` 环境变量加载并校验 [src/agentscope/app/_app.py:90-110,136]()。
- **可选服务与标志**：`enable_index_worker`、`enable_channel_worker`、`enable_scheduler`、`extra_credentials`、`extra_middlewares`、`extra_agent_middlewares`、`extra_agent_tools`、`custom_subagent_templates`、`custom_agent_cls`、`resource_access_policy`、`channels` 和 `download_secret` [src/agentscope/app/_app.py:121-139]()。

来源：[src/agentscope/app/_app.py:61-140]()

---

## 生命周期管理与资源生命周期

`lifespan(app: FastAPI)` 异步上下文管理器使用 `AsyncExitStack` 编排应用级资源的初始化与清理 [src/agentscope/app/_lifespan.py:37-49]()。

### 启动顺序与关闭顺序

1. **存储与传输**：进入 `storage` 和 `message_bus` 的异步上下文 [src/agentscope/app/_lifespan.py:61-62]()。
2. **工作区与知识库**：进入 `workspace_manager`、`knowledge_base_manager` 和 `blob_store` [src/agentscope/app/_lifespan.py:63-69]()。
3. **Hub**：进入 `app.state.mcp_hubs` 和 `app.state.skill_hubs` 中的每个 MCP Hub 和 Skill Hub，以维持持久化的注册表连接 [src/agentscope/app/_lifespan.py:73-77]()。
4. **管理器与分发器**：初始化 `BackgroundTaskManager`、`ChatRunRegistry`、`SchedulerManager`、`ResourceAccessService` 以及通道服务（`ChannelService`、`CredentialBindingService`、`ChannelLifecycleDispatcher`）[src/agentscope/app/_lifespan.py:79-165]()。
5. **聊天服务**：使用所有绑定的管理器和后台服务构造 `ChatService` [src/agentscope/app/_lifespan.py:167-171]()。

关闭时，`AsyncExitStack` 会严格按照相反顺序展开所有已进入的上下文，即使启动仅部分成功也能防止资源泄漏 [src/agentscope/app/_lifespan.py:40-45]()。

来源：[src/agentscope/app/_lifespan.py:37-171]()

---

## 依赖注入（`deps.py`）

`src/agentscope/app/deps.py` 模块提供 FastAPI 依赖提供函数，供各路由处理器提取请求作用域的状态和服务 [src/agentscope/app/deps.py:35-230]()。

| 依赖函数 | 返回类型 | 描述 |
| :--- | :--- | :--- |
| `get_current_user_id()` | `str` | 从 `X-User-ID` 请求头提取已认证用户 ID（缺失时返回 401）[src/agentscope/app/deps.py:35-57]() |
| `get_storage()` | `StorageBase` | 从 `request.app.state.storage` 获取存储后端 [src/agentscope/app/deps.py:60-70]() |
| `get_message_bus()` | `MessageBus` | 从 `request.app.state.message_bus` 获取消息总线 [src/agentscope/app/deps.py:72-82]() |
| `get_chat_service()` | `ChatService` | 获取聊天服务实例 [src/agentscope/app/deps.py:84-94]() |
| `get_realtime_service()` | `RealtimeService` | 获取实时智能体装配服务 [src/agentscope/app/deps.py:96-99]() |
| `get_resource_access_service()` | `ResourceAccessService` | 获取资源访问授权服务 [src/agentscope/app/deps.py:101-116]() |
| `get_session_service()` | `SessionService` | 获取会话管理服务 [src/agentscope/app/deps.py:118-129]() |
| `get_workspace_service()` | `WorkspaceService` | 获取工作区文件系统服务 [src/agentscope/app/deps.py:131-141]() |
| `get_chat_run_registry()` | `ChatRunRegistry` | 获取进行中运行的跟踪注册表 [src/agentscope/app/deps.py:143-153]() |
| `get_scheduler_manager()` | `SchedulerManager` | 获取由 APScheduler 支持的调度管理器 [src/agentscope/app/deps.py:155-165]() |
| `get_background_task_manager()` | `BackgroundTaskManager` | 获取后台任务跟踪器 [src/agentscope/app/deps.py:167-180]() |
| `get_sop_service()` | `SOPService` | 获取 SOP 服务实例 [src/agentscope/app/deps.py:182-192]() |
| `get_workspace_manager()` | `WorkspaceManagerBase` | 获取工作区管理器后端 [src/agentscope/app/deps.py:194-204]() |
| `get_download_secret()` | `str` | 获取文件下载令牌签名密钥 [src/agentscope/app/deps.py:206-215]() |
| `get_extra_agent_middlewares()` | `AgentMiddlewareFactory \| None` | 获取额外的智能体中间件工厂 [src/agentscope/app/deps.py:217-230]() |

来源：[src/agentscope/app/deps.py:35-230]()

---

## 内置路由参考

AgentScope 包含由 `create_app()` 挂载的内置 `APIRouter` 实例 [src/agentscope/app/_app.py:17-35]()。

| 路由对象 | 前缀 | 模块源 | 核心用途与操作 |
| :--- | :--- | :--- | :--- |
| `agent_router` | `/agent` | `_agent.py` | 智能体配置 CRUD（`AgentRecord`）[src/agentscope/app/_app.py:18]() |
| `chat_router` | `/chat` | `_chat.py` | 触发聊天执行（`ChatRequest`）[src/agentscope/app/_app.py:20]() |
| `session_router` | `/sessions` | `_session.py` | 会话管理、历史记录与 SSE 流式传输 [src/agentscope/app/_app.py:31]() |
| `credential_router` | `/credential` | `_credential.py` | API 密钥与凭据 CRUD [src/agentscope/app/_app.py:21]() |
| `model_router` | `/model` | `_model.py` | LLM 模型发现与参数设置 [src/agentscope/app/_app.py:27]() |
| `tts_model_router` | `/tts_model` | `_tts_model.py` | 文本转语音模型配置 [src/agentscope/app/_app.py:29]() |
| `embedding_model_router` | `/embedding_model` | `_embedding_model.py` | 嵌入模型列表与维度 [src/agentscope/app/_app.py:25]() |
| `schedule_router` | `/schedule` | `_schedule.py` | 基于 cron 的计划任务 CRUD [src/agentscope/app/_app.py:30]() |
| `workspace_router` | `/workspace` | `_workspace.py` | 文件系统、工具、MCP 和 Skill 检查 [src/agentscope/app/_app.py:34]() |
| `mcp_router` | `/mcp` | `_mcp.py` | Model Context Protocol 客户端管理 [src/agentscope/app/_app.py:26]() |
| `skill_router` | `/skill` | `_skill.py` | Skill 安装与管理 [src/agentscope/app/_app.py:32]() |
| `hub_router` | `/hub` | `_hub.py` | 从 MCP/Skill Hub 浏览和安装 [src/agentscope/app/_app.py:23]() |
| `knowledge_base_router`| `/knowledge_base`| `_knowledge_base.py` | RAG 知识库与文档解析 [src/agentscope/app/_app.py:24]() |
| `channel_router` | `/channel` | `_channel.py` | IM 平台绑定（钉钉、飞书、Discord）[src/agentscope/app/_app.py:19]() |
| `health_router` | `/health` | `_health.py` | 服务存活与就绪状态报告 [src/agentscope/app/_app.py:22]() |
| `realtime_router` | `/realtime` | `_realtime.py` | 实时语音会话配置与 ICE 服务器 [src/agentscope/app/_app.py:28]() |
| `sop_router` | `/sop` | `_sop.py` | 标准作业流程（SOP）状态检查 [src/agentscope/app/_app.py:33]() |

来源：[src/agentscope/app/_app.py:17-35]()

---

## 智能体装配与 `ChatService` 数据流

`ChatService` 是让智能体针对某个会话执行的单一事实来源 [src/agentscope/app/_service/_chat.py:140-153]()。HTTP 聊天触发器和后台唤醒分发器都会调用 `ChatService.run()`，从而通过 `MessageBus.session_run()` 确保一致的持久化、中间件装配和锁定语义。工具包通过 `get_toolkit()` 按轮次动态装配 [src/agentscope/app/_service/_toolkit.py:40-135]()。

**图：自然语言到代码实体映射：聊天执行流程**
```mermaid
graph TD
    UserAction["UserSubmitsChat"] -->|"HTTP POST /chat"| ChatRouter["chat_router"]
    WakeupEvent["ScheduledTrigger"] -->|"Dispatches"| WakeupDispatcher["WakeupDispatcher"]

    subgraph Code_Entity_Space
        ChatRouter -->|"Calls method"| ChatServiceRun["ChatService.run() [src/agentscope/app/_service/_chat.py:140]"]
        WakeupDispatcher -->|"Calls method"| ChatServiceRun
        
        ChatServiceRun -->|"Acquires lock"| MessageBus["MessageBus.session_run()"]
        ChatServiceRun -->|"Assembles toolkit"| Toolkit["get_toolkit() [src/agentscope/app/_service/_toolkit.py:40]"]
        ChatServiceRun -->|"Invokes agent"| AgentReply["Agent.reply_stream()"]
        
        AgentReply -->|"Publishes events"| EventBus["MessageBus.session_publish_event()"]
    end

    EventBus -->|"SSE Stream / Broadcast"| Frontend["FrontendSubscriberClient"]
```
来源：[src/agentscope/app/_service/_chat.py:140-153]()

---

## 协议中间件（`ag-ui`）

AgentScope 包含专用的 ASGI 中间件（`AGUIProtocolMiddleware`），用于桥接内部 `AgentEvent` 数据流与外部 UI 需求（例如 `ag-ui` 协议）[src/agentscope/app/middleware/_protocol/_agui.py:44-68]()。

- **流拦截**：包装 `text/event-stream` HTTP 响应，拦截原始 JSON 数据帧和 SSE 数据帧 [tests/agui_protocol_test.py:73-152]()。
- **协议映射**：将内部事件类型（`ReplyStartEvent`、`ReplyEndEvent`、`TextBlockDeltaEvent`、`ToolCallStartEvent` 等）转换为标准化协议事件（`RUN_STARTED`、`RUN_FINISHED`、`TEXT_DELTA`、`TOOL_CALL_START`）[src/agentscope/app/middleware/_protocol/_agui.py:71-190]()。

来源：[src/agentscope/app/middleware/_protocol/_agui.py:44-190]()、[tests/agui_protocol_test.py:73-152]()

---

## 扩展工厂

`create_app()` 接受多个工厂参数，以便在运行时装配期间动态自定义智能体行为：

- **`AgentMiddlewareFactory`**：一个异步工厂可调用对象，生成会话级或用户级中间件 [src/agentscope/app/_types.py:46-56]()。工厂签名支持 `(user_id, agent_id, session_id)`，或可选地接受 `workspace` [src/agentscope/app/_types.py:46-56]()。
- **`AgentToolFactory`**：一个异步工厂可调用对象，生成动态工具，按会话注册到智能体的工具包中，签名为 `(user_id, agent_id, session_id)`，返回一个可等待的 `ToolBase` 实例列表 [src/agentscope/app/_types.py:58-63]()。
- **`SubAgentTemplate`**：多智能体团队中 Worker 智能体的声明式蓝图，指定提示词、权限上下文和角色边界 [src/agentscope/app/_types.py:114-181]()。
- **`EventProjector`**：策略协议，定义 `maybe_project()`，用于跨会话镜像事件，以支持 HITL 进度跟踪等专用 UI 数据流 [src/agentscope/app/_types.py:66-112]()。

来源：[src/agentscope/app/_types.py:46-181]()

---

---

<!-- 6.2 -->
# 6.2 存储层与消息总线
## 目的与范围

存储层与消息总线为 AgentScope 2.0 多租户服务架构提供持久化与实时传输基础设施 [src/agentscope/app/message_bus/_base.py:4-9]()、[src/agentscope/app/storage/_base.py:29-30]()。**存储层**通过 `StorageBase` 实现（`RedisStorage` 和 `AsyncSQLAlchemyStorage`）管理智能体、会话、凭据、工具和对话历史的长期状态持久化 [src/agentscope/app/storage/_base.py:29-30]()、[src/agentscope/app/storage/_redis_storage.py:56-57]()、[src/agentscope/app/storage/_sql/_storage.py:95-109]()。**消息总线**（`MessageBus`、`RedisMessageBus`、`InMemoryMessageBus`）充当支持事务、可推送的传输层，用于实时事件流、基于队列的智能体收件箱和分布式同步 [src/agentscope/app/message_bus/_base.py:53-59]()、[src/agentscope/app/message_bus/_redis_message_bus.py:48-71]()、[src/agentscope/app/message_bus/_in_memory_message_bus.py:30-56]()。

来源：[src/agentscope/app/message_bus/_base.py:4-9]()、[src/agentscope/app/storage/_base.py:29-30]()、[src/agentscope/app/message_bus/_in_memory_message_bus.py:30-56]()

---

## 存储层架构

存储子系统将持久化操作抽象在 `StorageBase` 抽象基类之后 [src/agentscope/app/storage/_base.py:32-33]()。该接口定义了统一的异步契约，用于管理用户作用域实体、配置记录和关系层级 [src/agentscope/app/storage/_base.py:51-279]()。

### StorageBase 接口
`StorageBase` 定义了跨多个资源域的生命周期管理方法：
- **凭据**：`upsert_credential()`、`list_credentials()`、`get_credential()` 和 `delete_credential()` [src/agentscope/app/storage/_base.py:51-116]()。
- **MCP 客户端**：`upsert_mcp()`、`list_mcps()`、`get_mcp()`、`get_mcp_by_name()` 和 `delete_mcp()` [src/agentscope/app/storage/_base.py:119-204]()。
- **Skill**：`upsert_skill()`、`list_skills()`、`get_skill()`、`get_skill_by_name()` 和 `delete_skill()` [src/agentscope/app/storage/_base.py:207-279]()。
- **智能体与会话**：`upsert_agent()`、`list_agents()`、`get_agent()`、`delete_agent()`、`upsert_session()`、`list_sessions()`、`get_session()` 和 `delete_session()` [src/agentscope/app/storage/_base.py:51-279]()。

来源：[src/agentscope/app/storage/_base.py:32-279]()

---

### 具体后端

#### RedisStorage
`RedisStorage` 使用 `redis.asyncio` 实现 `StorageBase`，并利用 `RedisStorage.KeyConfig` 中定义的结构化键模板 [src/agentscope/app/storage/_redis_storage.py:56-138]()。
- **滑动 TTL**：支持可选的 `key_ttl` 参数，在每次写操作时刷新键的过期时间 [src/agentscope/app/storage/_redis_storage.py:152-176]()。
- **敏感信息清理**：使用 `_dump_with_secrets()` 确保敏感参数被安全序列化 [src/agentscope/app/storage/_redis_storage.py:30-32]()。
- **唯一性索引**：使用 Redis 哈希（`mcp_name_index`、`skill_name_index`）对工具和 Skill 名称实施按用户唯一的约束 [src/agentscope/app/storage/_redis_storage.py:82-86]()。

#### AsyncSQLAlchemyStorage
`AsyncSQLAlchemyStorage` 提供关系型后端，使用 SQLAlchemy 2.0 异步引擎（`AsyncEngine`、`AsyncSession`）[src/agentscope/app/storage/_sql/_storage.py:95-109]()。
- **朴素 UTC 时间戳**：使用 `_utcnow()` 和 `_to_naive_utc()` 规范化所有日期时间，确保分布式部署中的跨节点可比性 [src/agentscope/app/storage/_sql/_storage.py:72-92]()。
- **方言可移植性**：使用方言中立的结构，支持 SQLite（`sqlite+aiosqlite`）、PostgreSQL（`postgresql+asyncpg`）和 MySQL [src/agentscope/app/storage/_sql/_storage.py:3-9]()。
- **模式管理**：通过 `Base.metadata.create_all` 支持 `create_tables`，并通过 `auto_migrate` 在启动时执行 Alembic 升级脚本 [src/agentscope/app/storage/_sql/_storage.py:111-142]()。

来源：[src/agentscope/app/storage/_redis_storage.py:30-138]()、[src/agentscope/app/storage/_sql/_storage.py:72-160]()

---

## 关系模式、Alembic 与记录模型

`AsyncSQLAlchemyStorage` 中的关系后端将领域记录映射到 `src/agentscope/app/storage/_sql/_tables.py` 中定义的规范化 SQL 表。实体在持久化前被包装为 Pydantic 记录模型，将元数据（例如所有者 `user_id` 和时间戳）绑定到核心领域数据结构 [tests/storage_redis_test.py:42-53]()。

### 核心数据库表与记录模型
- `AgentRow` / `AgentRecord`：存储智能体定义、系统提示词和配置 blob（`AgentData`）[src/agentscope/app/storage/_sql/_tables.py:43-58]()、[tests/storage_redis_test.py:51-62]()。
- `SessionRow` / `SessionRecord`：维护会话状态、工作区绑定、`SessionOrigin`（`UserOrigin`、`ScheduleOrigin`、`ChannelOrigin`、`TeamOrigin`、`SOPOrigin`）以及关联的智能体引用 [src/agentscope/app/storage/_sql/_tables.py:43-58]()、[src/agentscope/app/storage/_model/_session.py:15-108]()。
- `MessageRow`：持久化与特定会话关联的顺序消息历史 [src/agentscope/app/storage/_sql/_tables.py:43-58]()。
- `CredentialRow` / `CredentialRecord`：存储每个用户的提供方认证负载 [src/agentscope/app/storage/_sql/_tables.py:43-58]()、[src/agentscope/app/storage/_model/__init__.py:12-12]()。
- `ScheduleRow` & `TeamRow`：管理循环任务定义与多智能体团队名册（`TeamData`）[src/agentscope/app/storage/_sql/_tables.py:43-58]()、[src/agentscope/app/storage/_model/__init__.py:54-54]()。

### 映射器与序列化契约
Pydantic 记录模型与 SQLAlchemy ORM 行之间的转换由 `src/agentscope/app/storage/_sql/_mappers.py` 中的 `_from_record()` 和 `_to_record()` 处理 [src/agentscope/app/storage/_sql/_mappers.py:54-137]()。信封字段（`id`、`created_at`、`updated_at`）和带索引的搜索属性被提升为专用列，其余属性以 JSON 形式存储在 `payload` 列中。

标题：存储实体映射
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        User["UserIdentity"]
        AgentDef["AgentDefinition"]
        ChatSess["ChatSession"]
        History["MessageHistory"]
        TeamDef["AgentTeam"]
        KBDef["KnowledgeBase"]
    end

    subgraph "CodeEntitySpace"
        UserID["user_id"]
        ARec["AgentRecord"]
        SRec["SessionRecord"]
        MsgList["List[Msg]"]
        TRec["TeamRecord"]
        KRec["KnowledgeBaseRecord"]
        SQLStorage["AsyncSQLAlchemyStorage"]
        MapperFrom["_from_record"]
        MapperTo["_to_record"]
    end

    User --> UserID
    AgentDef --> ARec
    ChatSess --> SRec
    History --> MsgList
    TeamDef --> TRec
    KBDef --> KRec

    ARec --> MapperFrom
    MapperFrom -->|"AgentRow"| SQLStorage
    SRec --> MapperFrom
    MapperFrom -->|"SessionRow"| SQLStorage

    SQLStorage -->|"MessageRow"| MsgList
    SQLStorage -->|"TeamRow"| TRec
    SQLStorage -->|"KnowledgeBaseRow"| KRec
```
来源：[src/agentscope/app/storage/_sql/_tables.py:43-58]()、[src/agentscope/app/storage/_sql/_mappers.py:54-137]()、[tests/storage_redis_test.py:42-62]()

---

## Redis 键配置与命名空间

`RedisStorage` 通过 `RedisStorage.KeyConfig` 中的嵌套模板组织多租户键 [src/agentscope/app/storage/_redis_storage.py:59-151]()。

| 实体 | 键模板 | Redis 数据结构 |
|:---|:---|:---|
| **智能体** | `agentscope:user:{user_id}:agent:{agent_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:71-71]() |
| **会话** | `agentscope:user:{user_id}:session:{session_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:72-72]() |
| **消息** | `agentscope:user:{user_id}:session:{session_id}:messages` | 列表 [src/agentscope/app/storage/_redis_storage.py:97-99]() |
| **凭据** | `agentscope:user:{user_id}:credential:{credential_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:68-70]() |
| **团队** | `agentscope:user:{user_id}:team:{team_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:130-131]() |
| **调度** | `agentscope:user:{user_id}:schedule:{schedule_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:104-104]() |
| **知识库** | `agentscope:user:{user_id}:knowledge_base:{knowledge_base_id}` | 哈希 [src/agentscope/app/storage/_redis_storage.py:133-136]() |

来源：[src/agentscope/app/storage/_redis_storage.py:59-151]()

---

## 消息总线抽象与消费模式

`MessageBus` 抽象基类提供实时消息传输层 [src/agentscope/app/message_bus/_base.py:53-59]()。它与 `StorageBase` 解耦，从而可以在关系数据库上持久化，同时利用高吞吐量的推送代理实现实时投递 [src/agentscope/app/message_bus/_base.py:4-9]()。

该接口提供正交的消费模式，通过 `MessageBusKeys` 中的辅助定义进行管理 [src/agentscope/app/message_bus/_base.py:53-475]()、[src/agentscope/app/message_bus/_keys.py:19-24]()：
1. **模式 A（排空队列）**（`queue_push()`、`queue_drain()`、`queue_delete()`）：带滑动 TTL 的读取即确认队列，用于智能体收件箱 [src/agentscope/app/message_bus/_base.py:96-169]()。
2. **模式 C（重放日志）**（`log_append()`、`log_read()`、`log_trim()`）：仅追加日志，支持基于游标的读取，用于 SSE 事件历史 [src/agentscope/app/message_bus/_base.py:176-240]()。
3. **模式 D（瞬态广播）**（`publish()`、`subscribe()`）：用于唤醒信号的即发即忘发布/订阅通道 [src/agentscope/app/message_bus/_base.py:273-308]()。
4. **模式 E（分布式锁）**（`acquire_lock()`、`is_locked()`、`try_lock()`、`unlock()`）：用于会话并发控制的互斥原语 [src/agentscope/app/message_bus/_base.py:358-401]()。
5. **模式 F（注册表映射）**（`registry_set()`、`registry_set_if()`、`registry_pop()`）：支持比较并设置语义的哈希映射，用于跟踪活动任务 [src/agentscope/app/message_bus/_base.py:411-475]()。

来源：[src/agentscope/app/message_bus/_base.py:53-475]()、[src/agentscope/app/message_bus/_keys.py:19-24]()

---

## 消息总线具体后端与 Lua 脚本

### RedisMessageBus
`RedisMessageBus` 基于 Redis 原语实现 `MessageBus` 协议 [src/agentscope/app/message_bus/_redis_message_bus.py:48-71]()。
- **队列与日志操作**：结合 Redis Streams 与 `_QUEUE_DRAIN_LUA` 等原子 Lua 脚本，以保证单消费者投递 [src/agentscope/app/message_bus/_redis_message_bus.py:21-27]()。
- **注册表与锁定**：使用 Redis 哈希配合自定义 Lua 脚本（`_REGISTRY_SET_IF_LUA`、`_REGISTRY_POP_LUA`），实现安全的条件更新与取一次（take-once）语义 [src/agentscope/app/message_bus/_redis_message_bus.py:32-45]()。

### InMemoryMessageBus
`InMemoryMessageBus` 提供纯 Python、由 `asyncio` 支持的 `MessageBus` 实现，专为单进程开发、测试和无外部依赖的降级场景设计 [src/agentscope/app/message_bus/_in_memory_message_bus.py:4-16]()。它将各模式映射到内部列表、字典以及 `asyncio.Queue`/`asyncio.Lock` 原语 [src/agentscope/app/message_bus/_in_memory_message_bus.py:30-56]()。

标题：消息总线数据流
```mermaid
sequenceDiagram
    participant CS as "ChatService"
    participant BUS as "RedisMessageBus"
    participant REDIS as "Redis"
    participant SUB as "SSESubscriber"

    CS->>BUS: "acquire_lock(session_id)"
    BUS->>REDIS: "SET lock:session:{sid} NX EX 600"
    REDIS-->>BUS: "OK"
    
    CS->>BUS: "log_append(session_id, event)"
    par Replay Log Mode C
        BUS->>REDIS: "XADD stream:replay:{sid} MAXLEN 1000"
    and Live Stream Mode D
        BUS->>REDIS: "PUBLISH stream:live:{sid} event"
    end
    REDIS-->>SUB: "Event delivered via Pub/Sub"
    
    CS->>BUS: "exit context"
    BUS->>REDIS: "DEL lock:session:{sid}"
```

标题：协调与分发架构
```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        AgentWakeup["AgentWakeupRequest"]
        SessionCancel["SessionCancellation"]
        ChannelLife["ChannelHeartbeat"]
    end

    subgraph "CodeEntitySpace"
        WUP["MessageBusKeys.session_events()"]
        CAN["MessageBusKeys.session_lock()"]
        LIFE["MessageBusKeys.projection_namespace()"]
        WD["WakeupDispatcher"]
        CD["CancelDispatcher"]
        CLD["ChannelLifecycleDispatcher"]
        CRR["ChatRunRegistry"]
        RMB["RedisMessageBus"]
        IMB["InMemoryMessageBus"]
    end

    AgentWakeup --> WUP
    SessionCancel --> CAN
    ChannelLife --> LIFE

    WUP -->|"subscribe"| WD
    CAN -->|"acquire"| CD
    LIFE -->|"project"| CLD

    WD -->|"ChatService.run()"| CRR
    CD -->|"task.cancel()"| CRR
    CLD -->|"reconcile()"| CRR

    RMB --> WUP
    IMB --> WUP
```
来源：[src/agentscope/app/message_bus/_redis_message_bus.py:21-71]()、[src/agentscope/app/message_bus/_keys.py:67-149]()、[src/agentscope/app/message_bus/_in_memory_message_bus.py:30-88]()

---

---

<!-- 6.3 -->
# 6.3 会话管理与聊天执行
## 目的与范围

在 AgentScope 2.0 中，会话管理与聊天执行为多租户、生产级智能体服务提供稳健的后端基础设施 [src/agentscope/app/_service/_chat.py:2-13]()。该子系统通过分布式锁保证每个会话的智能体执行串行化 [src/agentscope/app/_service/_chat.py:146-153]()，提供可靠的事件广播与持久重放日志 [src/agentscope/app/_service/_chat.py:9-13]()，并支持由后台完成、工具事件或调度触发器触发的空闲会话异步恢复。

**范围**：本页涵盖 `ChatService` [src/agentscope/app/_service/_chat.py:140-153]()、`ChatRunRegistry` [src/agentscope/app/_lifespan.py:84-89]()、唤醒与取消分发器、`BackgroundTaskManager` [src/agentscope/app/_lifespan.py:79-82]()、中间件栈（`InboxMiddleware`、`StateChangeMiddleware`、`ToolOffloadMiddleware`、`SOPStepSubmitMiddleware`、`TeamMemberLoopMiddleware`、`RAGMiddleware`、`TTSMiddleware`）[src/agentscope/app/_service/_chat.py:45-52]()、收件箱交接协议 [src/agentscope/app/_bus_ops.py:23-30]()、RAG 与 TTS 集成，以及底层的会话与工作区服务 [src/agentscope/app/_service/_session.py:98-140]()。

来源：[src/agentscope/app/_service/_chat.py:2-153]()、[src/agentscope/app/_lifespan.py:79-89]()、[src/agentscope/app/_service/_session.py:98-140]()

---

## 聊天执行架构（`ChatService`）

`ChatService` 是让智能体针对特定会话执行的单一事实来源 [src/agentscope/app/_service/_chat.py:2-7]()。HTTP REST 聊天端点和异步唤醒分发器都会经由 `ChatService.run` 路由，确保一致的校验、中间件装配和状态持久化 [src/agentscope/app/_service/_chat.py:140-148]()。

### `ChatService.run` 工作流程

1.  **分布式会话锁定**：`ChatService` 将执行包装在 `MessageBus.session_run` 中，该方法获取会话键上的分布式锁 [src/agentscope/app/_service/_chat.py:146-153]()。这保证在所有集群副本中，每个会话最多只有一个活动执行。
2.  **资源解析**：它通过 `ResourceAccessService` 解析智能体记录，使用 `WorkspaceManagerBase` 构建或挂载会话的隔离工作区，并初始化模型与工具包配置 [src/agentscope/app/_service/_chat.py:155-195]()。
3.  **消息输入处理**：用户输入或续接提示词会被摄取并通过 `StorageBase` 持久化。如果作为没有新输入的唤醒触发器运行，它会使用收件箱交接机制消费会话消息收件箱中的待处理条目。
4.  **智能体回复流**：它调用 `agent.reply_stream()`，同时通过会话事件发布原语将每个产生的 `AgentEvent` 扇出到实时发布/订阅通道和持久重放日志。
5.  **状态同步**：完成后，更新后的 `AgentState` 和最终消息会被提交回 `StorageBase` [src/agentscope/app/_service/_chat.py:2-7]()。

### 代码到概念桥接：聊天执行

```mermaid
graph TD
    subgraph CodeEntitySpace
        CS["ChatService.run"]
        MB["MessageBus.session_run"]
        AS["StorageBase"]
        WM["WorkspaceManagerBase"]
        AG["Agent.reply_stream"]
        PSE["publish_session_event"]
    end

    subgraph NaturalLanguageSpace
        Lock[""Distributed Session Lock""]
        Persistence[""Durable State & Message Storage""]
        SandboxedSpace[""Per-Session Workspace Isolation""]
        Stream[""Live Event Streaming & Replay Log""]
    end

    CS -->|"acquires"| MB
    MB -->|"implements"| Lock
    CS -->|"persists to"| AS
    AS -->|"manages"| Persistence
    CS -->|"allocates via"| WM
    WM -->|"provides"| SandboxedSpace
    CS -->|"drives"| AG
    AG -->|"emits events to"| PSE
    PSE -->|"publishes to"| Stream
```
*图：ChatService 代码到概念映射*

来源：[src/agentscope/app/_service/_chat.py:2-195]()、[src/agentscope/app/_bus_ops.py:23-30]()

---

## 生命周期、并发与分发器

AgentScope 使用集成到 FastAPI 应用生命周期中的专用注册表和分发器，跨 Worker 节点协调分布式后台工作 [src/agentscope/app/_lifespan.py:37-103]()。

### 关键组件

-   **`ChatRunRegistry`**：一个进程内注册表，跟踪所有进行中的聊天运行 `asyncio.Task` 实例 [src/agentscope/app/_lifespan.py:84-89]()。它使优雅关闭流程和取消分发器能够精确地定位活动任务。
-   **分发器（`WakeupDispatcher`、`CancelDispatcher`）**：通过 `MessageBus` 订阅唤醒与取消信号 [src/agentscope/app/_lifespan.py:14-14]()。当后台任务完成或计划任务触发时，唤醒分发器会触发 `ChatService.run`，以处理空闲或休眠会话的待处理收件箱条目。运行触发器通过 `MessageBusKeys` 进行类型标注。
-   **`BackgroundTaskManager`**：管理从主智能体循环中卸载的长时间运行工具执行 [src/agentscope/app/_lifespan.py:79-82]()。它使用元数据（`session_id`、`agent_id`、`user_id`）注册运行中的任务，以便工具取消或超时监控可以异步运行。

### 代码到概念桥接：并发与分发器

```mermaid
graph TD
    subgraph CodeEntitySpace
        WD["WakeupDispatcher"]
        CRR["ChatRunRegistry"]
        BTM["BackgroundTaskManager"]
        MB["MessageBus"]
    end

    subgraph NaturalLanguageSpace
        Wakeup[""Idle Session Wakeup & Inbox Drain""]
        TaskTrack[""Process-Level Asyncio Task Registry""]
        BgExec[""Long-Running Tool Offloading""]
    end

    WD -->|"subscribes via"| MB
    WD -->|"triggers"| Wakeup
    CRR -->|"records"| TaskTrack
    BTM -->|"manages"| BgExec
```
*图：并发与分发器映射*

来源：[src/agentscope/app/_lifespan.py:14]()、[src/agentscope/app/_lifespan.py:79-89]()

---

## 中间件集成流水线

`ChatService` 使用一套完整的中间件栈装配智能体，在关键生命周期钩子处拦截执行 [src/agentscope/app/_service/_chat.py:45-52]()。

### 中间件角色与钩子

| 中间件 | 目标钩子 | 描述 |
| :--- | :--- | :--- |
| `InboxMiddleware` | `on_reasoning` | 排空会话的 `MessageBus` 收件箱队列，并将待处理提示（例如工具完成结果或团队消息）作为 `HintBlock` 实例注入智能体上下文 [src/agentscope/app/_service/_chat.py:46]()。 |
| `StateChangeMiddleware` | `on_reply`、`on_acting` | 监控对任务列表、子智能体结构或权限上下文的修改，并向 UI 客户端发出 `CustomEvent` 通知 [src/agentscope/app/_service/_chat.py:48]()。 |
| `ToolOffloadMiddleware` | `on_acting` | 拦截工具执行；如果工具超过时间限制，则将调用卸载到 `BackgroundTaskManager`，产生一个合成的运行中响应，并在完成时安排异步唤醒 [src/agentscope/app/_service/_chat.py:49]()。 |
| `SOPStepSubmitMiddleware` | `on_acting` | 处理 SOP 步骤提交状态并触发阶段推进。 |
| `TeamMemberLoopMiddleware` | `on_reasoning` | 协调 Leader 与 Worker 智能体的团队交互循环 [src/agentscope/app/_service/_chat.py:50]()。 |
| `RAGMiddleware` | `on_reasoning` | 将知识库搜索结果作为静态提示注入，或向智能体工具包提供动态检索工具 [src/agentscope/app/_service/_chat.py:52]()。 |
| `TTSMiddleware` | `on_reply` | 将文本转语音合成集成到智能体回复流中，为助手消息附加音频块 [src/agentscope/app/_service/_chat.py:52]()。 |

### 收件箱交接协议

生产者与正在运行的智能体轮次通过 `_bus_ops.py` 中的辅助函数协调收件箱条目：
-   `deliver_to_inbox`：将负载推送到每会话收件箱队列，并在当前没有 Worker 注册为消费该会话时，将唤醒信号入队 [src/agentscope/app/_bus_ops.py:23-30]()。
-   `register_inbox_consumer` / `abandon_inbox_consumer` / `has_pending_inbox_or_release`：确保即将结束的运行在释放其消费者状态之前最后一次检查收件箱，防止负载恰好在运行完成时到达的竞态条件 [src/agentscope/app/_bus_ops.py:23-30]()。

### 数据流：后台工具完成与智能体唤醒

```mermaid
sequenceDiagram
    participant BT as BackgroundTaskManager
    participant MB as MessageBus
    participant WD as WakeupDispatcher
    participant CS as ChatService
    participant IM as InboxMiddleware
    participant AG as Agent

    Note over BT: "Long-Running Tool Finishes"
    BT->>MB: "Deliver Result to Session Inbox (deliver_to_inbox)"
    MB->>WD: "Enqueue Wakeup Signal (enqueue_run_trigger)"
    WD->>CS: "run(session_id, input=None)"
    CS->>IM: "on_reasoning() hook"
    IM->>MB: "Drain Inbox (has_pending_inbox_or_release)"
    IM-->>AG: "Inject HintBlock (Tool Result)"
    AG->>AG: "Resume ReAct Loop with Result"
```
*图：后台工具完成与智能体唤醒时序*

来源：[src/agentscope/app/_service/_chat.py:45-52]()、[src/agentscope/app/_bus_ops.py:23-30]()

---

## RAG 与 TTS 集成

`ChatService` 在运行时动态集成检索增强生成与文本转语音能力：
-   **RAG 集成**：使用 `KnowledgeBaseManagerBase` 和会话特定的知识库配置实例化 `RAGMiddleware`，以将相关文档块注入智能体上下文或提供搜索工具 [src/agentscope/app/_service/_chat.py:32]()、[src/agentscope/app/_service/_chat.py:52]()。
-   **TTS 集成**：通过 `get_tts_model` 实例化 `TTSMiddleware`，将 `agent.reply_stream()` 期间生成的文本响应合成为语音音频 [src/agentscope/app/_service/_chat.py:63]()、[src/agentscope/app/_service/_chat.py:52]()。

来源：[src/agentscope/app/_service/_chat.py:32]()、[src/agentscope/app/_service/_chat.py:52]()、[src/agentscope/app/_service/_chat.py:63]()

---

## 会话与工作区服务

为聊天执行流水线提供支持的是专用服务类，它们负责管理高层持久化与沙箱供给 [src/agentscope/app/_service/_session.py:98-140]()。

-   **`SessionService`**：管理会话 CRUD 操作、会话列表、历史裁剪和级联清除（通过 `StorageBase` 删除关联的存储记录、向量索引和消息总线队列）[src/agentscope/app/_service/_session.py:98-140]()。它计算统一的 `SessionStatus` 指示符，将来自消息总线的集群存活状态与持久化的挂起状态相结合 [src/agentscope/app/_service/_session.py:61-96]()：
    -   `RUNNING`：集群中的某个 Worker 持有该会话的运行租约 [src/agentscope/app/_service/_session.py:78-80]()。
    -   `IDLE`：没有 Worker 正在运行该会话，且上下文未处于挂起状态 [src/agentscope/app/_service/_session.py:81-83]()。
    -   `AWAITING_PERMISSION`：持久化的上下文尾部存在等待人工权限（HITL）的工具调用 [src/agentscope/app/_service/_session.py:83-85]()。
    -   `AWAITING_EXTERNAL_RESULT`：持久化的上下文尾部存在已分派给外部执行器的工具调用 [src/agentscope/app/_service/_session.py:86-90]()。
-   **`WorkspaceService`**：直接与 `WorkspaceManagerBase` 交互，以供给、重置和检查与用户会话或智能体关联的沙箱环境。它处理文件暂存、MCP 服务器绑定和 Skill 索引同步。

来源：[src/agentscope/app/_service/_session.py:61-140]()

---

---

<!-- 6.4 -->
# 6.4 调度器与定时任务
## 目的与范围

本节记录 AgentScope 2.0 应用层中基于 cron 的调度子系统。调度器通过利用 `SchedulerManager` 和 `APScheduler`，支持长时间运行的自动化工作流——例如周期性报告生成、后台监控和定时告警。被触发的运行会在核心会话基础设施、工作区隔离策略和中间件流水线中执行。

来源：[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:33-53]()

---

## 调度器架构与 SchedulerManager

定时任务的核心编排器是 `SchedulerManager`，它封装了一个内存中的 `APScheduler` `AsyncIOScheduler` 实例 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:33-90]()。

### 所有权与同步
- **计时器所有权**：由于 APScheduler 维护内存中的作业存储，多副本部署中应当**恰好有一个节点**启用调度器（`enabled=True`）[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:45-52]()。其他节点仍可通过存储创建、更新和删除调度计划，但它们不会触发这些计划 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:79-83]()。
- **事实来源**：存储充当最终的事实来源 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:50-51]()。持有计时器的节点会定期将活动作业与存储进行对账（`RECONCILE_INTERVAL_SECS = 60`）[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:55-57]()。
- **即时通知**：通过 API 路由或工具创建或修改调度计划时，会调用 `notify_changed(schedule_id)`，立即提示调度器持有者重新加载作业，而无需等待周期性对账过程 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:50-52]()，[src/agentscope/app/_router/_schedule.py:134-136]()。
- **异步上下文生命周期**：通过 `__aenter__` 和 `__aexit__` 管理，它们会启动/停止底层 `AsyncIOScheduler`、生命周期后台任务和周期性对账器 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:100-146]()。

来源：[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:33-146]()，[src/agentscope/app/_router/_schedule.py:134-136]()

---

## 触发器执行流程与数据流

当定时触发器触发时，`SchedulerManager` 会执行一个通过 `_build_trigger()` 构建的无参数协程 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:151-164]()。触发器不会直接调用 `ChatService`，而是通过消息总线基础设施推送工作 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:37-43]()。

### 自然语言空间到代码实体空间：触发器执行

```mermaid
graph TD
    subgraph Natural_Language_Space
        UserIntent[""User intent for recurring task""] --> CronExpr[""Cron Expression & Timezone""]
    end

    subgraph APScheduler_Space
        CronExpr --> APScheduler[""AsyncIOScheduler""]
        APScheduler --> TriggerFire[""Job Trigger Event""]
    end

    subgraph SchedulerManager_Space
        TriggerFire --> BuildTrigger[""SchedulerManager._build_trigger()""]
        BuildTrigger --> CheckEnabled[""ScheduleData.enabled check""]
        CheckEnabled --> ResolveSession[""Session Resolution stateful vs fresh""]
    end

    subgraph Message_Bus_Space
        ResolveSession --> CreateHint[""Wrap Prompt in HintBlock scheduled-task""]
        CreateHint --> DeliverInbox[""deliver_to_inbox()""]
        DeliverInbox --> RedisBus[""RedisMessageBus""]
        RedisBus --> EnqueueWake[""MessageBus.enqueue_run_trigger kind='wake'""]
    end

    subgraph Chat_Service_Space
        EnqueueWake --> WakeupDisp[""WakeupDispatcher""]
        WakeupDisp --> ChatServiceRun[""ChatService.run()""]
        ChatServiceRun --> AgentLoop[""Agent ReAct Loop Execution""]
    end
```
来源：[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:151-214]()，[tests/service_scheduler_test.py:113-192]()

---

## 持久化与 ScheduleRecord

调度计划以 `ScheduleRecord` 条目的形式持久化到存储后端，从而在进程重启后仍能保留 [src/agentscope/app/storage/_model/_schedule.py:108-117]()。

### 数据模型结构
- **标识符**：`id`（唯一的调度计划 UUID）、`user_id`（所有者）和 `agent_id`（要执行的智能体）[src/agentscope/app/_router/_schedule.py:108-113]()。
- **ScheduleData**：封装配置参数：
  - `name` 和 `description` [src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:28-33]()
  - `cron_expression` 和 `timezone`（根据 IANA 时区进行验证）[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:35-43]()
  - `enabled`（布尔启用开关）[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:45-49]()
  - `started_at` 和 `ended_at` 时间范围 [src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:51-61]()
  - `stateful`（如果为 `True`，则复用会话 `{record_id}_stateful`；如果为 `False`，则每次触发时创建全新会话）[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:63-67]()
  - `permission_mode`（由于不存在用户，默认为 `PermissionMode.DONT_ASK`）[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:69-76]()
  - `chat_model_config`（继承的模型凭据与参数设置）[src/agentscope/app/_router/_schedule.py:119-119]()
  - `source`（指示 `ScheduleSource.USER` 还是 `ScheduleSource.AGENT`）[src/agentscope/app/storage/_model/_schedule.py:13-22]()

来源：[src/agentscope/app/storage/_model/_schedule.py:1-117]()，[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:25-78]()，[src/agentscope/app/_router/_schedule.py:108-119]()

---

## 调度元工具

AgentScope 提供内置元工具，使智能体能够在运行时以编程方式检查和管理自己的定时任务 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:17]()。

| 工具名称 | 类名 | 描述 |
| :--- | :--- | :--- |
| `ScheduleCreate` | `ScheduleCreate` | 为智能体创建一个新的基于 cron 的周期性任务 [src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:79-89]() |
| `ScheduleList` | `ScheduleList` | 列出当前用户拥有的所有活动调度计划 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:17]() |
| `ScheduleDelete` | `ScheduleDelete` | 停止并删除现有调度计划，清理存储、会话和消息总线绑定 [src/agentscope/app/_manager/_scheduler/_tools/_schedule_delete.py:27-34]() |
| `ScheduleView` | `ScheduleView` | 检索调度计划的详细配置与执行元数据 [src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:17]() |

来源：[src/agentscope/app/_manager/_scheduler/_scheduler_manager.py:17]()，[src/agentscope/app/_manager/_scheduler/_tools/_schedule_create.py:79-115]()，[src/agentscope/app/_manager/_scheduler/_tools/_schedule_delete.py:27-43]()

---

## 调度路由端点

FastAPI 应用通过 `/schedule` 前缀下的 `schedule_router` 暴露调度管理操作 [src/agentscope/app/_router/_schedule.py:31-35]()。

### 端点概览
- `GET /schedule/`：列出已认证用户拥有的所有调度计划 [src/agentscope/app/_router/_schedule.py:38-58]()。
- `POST /schedule/`：通过 `ResourceAccessService` 验证智能体可见性和凭据引用，构造 `ScheduleRecord`，验证 cron 表达式和时区，将其持久化到存储，并通知 `SchedulerManager` [src/agentscope/app/_router/_schedule.py:61-138]()。
- `PATCH /schedule/{schedule_id}`：部分更新调度属性，重新验证约束，并触发调度器对账 [src/agentscope/app/_router/_schedule.py:141-200]()。
- `DELETE /schedule/{schedule_id}`：从存储中移除该调度计划并停止其执行 [src/agentscope/app/_router/_schedule.py:203-207]()。

### 自然语言空间到代码实体空间：REST API 与验证流程

```mermaid
graph TD
    subgraph Natural_Language_Space
        UserRequest[""User API request to create/update schedule""] --> CronDesc[""Cron text & timezone configuration""]
    end

    subgraph Router_Endpoint_Space
        CronDesc --> ScheduleRouter[""schedule_router endpoint in _schedule.py""]
        ScheduleRouter --> ResolveAccess[""ResourceAccessService.resolve_agent()""]
        ResolveAccess --> ResolveCred[""ResourceAccessService.get_resource CREDENTIAL""]
    end

    subgraph Validation_And_Storage_Space
        ResolveCred --> BuildRecord[""Construct ScheduleRecord & ScheduleData""]
        BuildRecord --> ValidateSched[""SchedulerManager.validate_schedule()""]
        ValidateSched -- "Invalid raises 422" --> HttpError[""HTTPException 422 Unprocessable Content""]
        ValidateSched -- "Valid" --> StorageUpsert[""StorageBase.upsert_schedule()""]
        StorageUpsert --> NotifySched[""SchedulerManager.notify_changed()""]
    end
```
来源：[src/agentscope/app/_router/_schedule.py:31-207]()，[src/agentscope/app/storage/_model/_schedule.py:108-117]()，[tests/schedule_router_test.py:25-122]()

---

---

<!-- 6.5 -->
# 6.5 智能体团队
本页的目的与范围是记录 AgentScope 2.0 中的多智能体团队系统。这包括分层的领导者/工作者会话架构、团队工具实现（`TeamCreate`、`AgentCreate`、`AgentInvite`、`TeamSay`、`TeamDelete`）[src/agentscope/app/_tool/__init__.py]()、`TeamRecord`、`TeamData` 和 `TeamMember` 存储模型 [src/agentscope/app/storage/_model/_team.py:10-124]()、工具包角色门控 [src/agentscope/app/_service/_toolkit.py:40-135]()、状态变更与事件通知、收件箱交接协议 [tests/service_inbox_handoff_test.py:31-176]()，以及通过 `SessionService` 进行的级联删除 [src/agentscope/app/_service/_session.py:98-140]()。

---

## 架构概览与领导者/工作者会话

多智能体团队系统将单智能体 ReAct 循环扩展为协作网络，其中**领导者智能体（Leader Agent）**可以动态生成、配置和协调**工作者智能体（Worker Agents）**。

- **领导者-工作者关系**：领导者智能体启动一个团队，并使用 `AgentCreate` 生成工作者 [src/agentscope/app/_tool/_agent_create.py:146-176]()。
- **智能体借用**：领导者可以通过 `AgentInvite` 将用户拥有的现有智能体“邀请”到团队中 [src/agentscope/app/_tool/_agent_invite.py:141-153]()。这通过在现有 `AgentRecord` 之上铸造一个新的、团队范围的 `SessionRecord` 来借用预先存在的智能体。
- **会话隔离**：每个工作者智能体都在自己的会话中运行，由会话服务跟踪，并由隔离的存储提供支持。
- **通信**：协调通过 `TeamSay` 进行，它利用消息总线推送消息并触发运行 [src/agentscope/app/_tool/_team_say.py:121-148]()。
- **工具包角色门控**：工具包装配（`get_toolkit`）会根据调用方解析出的 `team_role`（`"leader"` 或 `"worker"`）注入团队工具 [src/agentscope/app/_service/_toolkit.py:73-75]()。

| 实体 | 角色 | 来源属性 | 工具集 |
| :--- | :--- | :--- | :--- |
| **领导者（Leader）** | 编排者 | `user` | `TeamCreate`、`AgentCreate`、`AgentInvite`、`TeamSay`、`TeamDelete` |
| **工作者（创建）** | 专家 | `team` | `TeamSay`（工作者角色） |
| **工作者（邀请）** | 专家 | `user` | `TeamSay`（工作者角色） |

### 图：团队创建与工具包装配

```mermaid
graph TD
    subgraph "Natural Language Space"
        NL_Leader["LeaderAgentDecidesToCreateATeam"]
    end

    subgraph "Code Entity Space"
        GT["get_toolkit"]
        TC["TeamCreate"]
        AC["AgentCreate"]
        AI["AgentInvite"]
        TS["TeamSay"]
        TD["TeamDelete"]
        ST["StorageBase"]
        TR["TeamRecord"]
        SR["SessionRecord"]
        AR["AgentRecord"]
        MB["MessageBus"]
        WM["WorkspaceManagerBase"]
        SCHED["SchedulerManager"]
        BTM["BackgroundTaskManager"]
        RAS["ResourceAccessService"]
        TK["Toolkit"]
    end

    NL_Leader --> GT
    GT -- "if_team_role_leader" --> TC
    GT -- "if_team_role_leader" --> AC
    GT -- "if_team_role_leader" --> AI
    GT -- "if_team_role_leader_or_worker" --> TS
    GT -- "if_team_role_leader" --> TD

    TC --> ST
    AC --> ST
    AC --> SR
    AC --> AR
    AI --> ST
    AI --> SR
    AI --> AR
    TS --> MB
    TD --> ST

    GT -- "uses" --> ST
    GT -- "uses" --> WM
    GT -- "uses" --> SCHED
    GT -- "uses" --> BTM
    GT -- "uses" --> MB
    GT -- "uses" --> RAS
    GT -- "returns" --> TK
```
来源：[src/agentscope/app/_service/_toolkit.py:40-135]()，[src/agentscope/app/_tool/_agent_create.py:146-176]()，[src/agentscope/app/_tool/_team_say.py:78-148]()，[src/agentscope/app/storage/_model/_team.py:100-124]()

---

## 团队数据模型与存储

团队由 `TeamRecord`、`TeamData` 和 `TeamMember` 模型表示 [src/agentscope/app/storage/_model/_team.py:10-124]()。

### 团队成员结构
`TeamMember` 模型维护带角色的显式成员名册 [src/agentscope/app/storage/_model/_team.py:10-53]()：
- **`role='created'`**：通过 `AgentCreate` 从 `SubAgentTemplate` 生成。团队解散时会完全删除。
- **`role='invited'`**：通过 `AgentInvite` 借用的用户拥有的智能体。仅清理团队范围的会话；底层 `AgentRecord` 会保留。

诸如 `_ensure_team_members` 和 `_resolve_team_leader` 之类的存储工具负责旧版 `member_ids` 的惰性迁移和运行时领导者解析 [src/agentscope/app/storage/_model/_team.py:74-122]()。

来源：[src/agentscope/app/storage/_model/_team.py:10-124]()

---

## 子智能体模板与权限合并

`SubAgentTemplate` 作为通过 `AgentCreate` 生成的工作者智能体的蓝图 [src/agentscope/app/_tool/_agent_create.py:45-65]()。

### 配置继承
当创建智能体时，`_merge_leader_permissions` 会将模板的配置与领导者的运行时 `PermissionContext` 合并 [src/agentscope/app/_tool/_agent_create.py:67-112]()：
- **`override_leader_mode`**：如果为 `False`，工作者继承领导者的 `PermissionMode` [src/agentscope/app/_tool/_agent_create.py:94-95]()。
- **`extend_leader_permission_rules`**：在模板规则之后追加领导者权限规则 [src/agentscope/app/_tool/_agent_create.py:104-110]()。
- **`extend_leader_working_directories`**：合并来自领导者上下文的工作目录 [src/agentscope/app/_tool/_agent_create.py:97-102]()。

来源：[src/agentscope/app/_tool/_agent_create.py:45-112]()

---

## 核心团队工具与基类

所有团队工具都继承自 `_TeamToolBase`，绑定请求作用域标识符（`user_id`、`session_id`、`agent_id`）和共享依赖（`storage`、`message_bus`、`workspace_manager`）。

- **`TeamCreate`**：初始化 `TeamRecord`，并将 `team_id` 标记到调用会话上 [tests/service_team_tools_test.py:178-214]()。
- **`AgentCreate`**：生成新的工作者智能体，创建 `SessionRecord`，并初始化其执行运行 [src/agentscope/app/_tool/_agent_create.py:146-176]()。
- **`AgentInvite`**：通过铸造团队范围的会话来借用现有的用户拥有的智能体 [src/agentscope/app/_tool/_agent_invite.py:141-153]()。
- **`TeamDelete`**：通过将清理级联委托给 `SessionService.delete_team` 来解散团队 [src/agentscope/app/_service/_session.py:98-140]()。
- **`TeamSay`**：向队友发送消息或向所有队友广播，并根据调用方是 `leader` 还是 `worker` 调整其描述 [src/agentscope/app/_tool/_team_say.py:78-120]()。

来源：[src/agentscope/app/_tool/_agent_create.py:146-176]()，[src/agentscope/app/_tool/_agent_invite.py:141-153]()，[src/agentscope/app/_tool/_team_say.py:78-120]()，[src/agentscope/app/_service/_session.py:98-140]()，[tests/service_team_tools_test.py:178-214]()

---

## 消息路由、收件箱交接与投递

会话间消息传递依赖于消息总线以及通过 `deliver_to_inbox` 管理的收件箱注入模式 [src/agentscope/app/_bus_ops.py:23-30]()，并通过 `register_inbox_consumer` 和 `has_pending_inbox_or_release` 进行协调 [tests/service_inbox_handoff_test.py:68-102]()。当工作者轮次结束或失败时，通知和提示会直接投递到目标收件箱。

### 图：消息路由与投递

```mermaid
graph TD
    subgraph "Natural Language Space"
        NL_Msg["WorkerReportsResultOrLeaderSendsInstruction"]
    end

    subgraph "Code Entity Space"
        TS["TeamSay"]
        MB["MessageBus"]
        DTI["deliver_to_inbox"]
        WAKE["enqueue_run_trigger"]
        HINT["HintBlock"]
        TEXT["TextBlock"]
        TC["ToolChunk"]
    end

    NL_Msg --> TS
    TS -- "resolves_recipients" --> DTI
    DTI -- "pushes" --> HINT
    DTI -- "pushes" --> WAKE
    TS -- "returns" --> TC
    TS -- "returns" --> TEXT
```
来源：[src/agentscope/app/_tool/_team_say.py:121-148]()，[src/agentscope/app/_bus_ops.py:23-30]()

---

---

<!-- 6.6 -->
# 6.6 Hub 系统
AgentScope 2.0 中的 Hub 系统提供了一种标准化机制，用于浏览、搜索外部资源——具体来说是 **模型上下文协议（MCP）** 服务器和**技能（Skills）**——并将其安装到用户资源库，随后安装到智能体工作区。它将各种上游注册表（例如 GitHub 和 ClawHub）抽象为供智能体服务使用的统一接口。

来源：[src/agentscope/app/_router/_hub.py:2-10]()

## 核心架构

系统建立在定义如何查询注册表以及如何下载资源的抽象基类层级之上。

### Hub 基础接口
所有 Hub 都继承自 `HubBase`，其为 UI 渲染提供元数据。
*   **`HubBase`**：定义于 `src/agentscope/app/hub/_base.py`，包含 `hub_id`、`display_name`、`description` 和 `icon_url` [src/agentscope/app/hub/_base.py:16-56]()。
*   **`MCPHubBase`**：定义于 `src/agentscope/app/hub/_mcp/_base.py`，它扩展了 `HubBase`，提供列出 MCP 卡片（`list_mcps`）和检索特定卡片（`get_mcp`）的方法 [src/agentscope/app/hub/_mcp/_base.py:1-69]()。
*   **`SkillHubBase`**：定义于 `src/agentscope/app/hub/_skill/_base.py`，它扩展了 `HubBase`，提供列出技能卡片（`list_skills`）、获取卡片详情（`get_skill`）和下载技能归档（`download`）的方法 [src/agentscope/app/hub/_skill/_base.py:1-125]()。

来源：[src/agentscope/app/hub/_base.py:16-56]()，[src/agentscope/app/hub/_mcp/_base.py:1-69]()，[src/agentscope/app/hub/_skill/_base.py:1-125]()

### 资源流转图
该图展示了资源如何从远程注册表进入活动的 AgentScope 工作区，将自然语言空间与代码实体连接起来。

```mermaid
graph TD
    GH["GitHubMCPRegistry"] --> GH_Hub["GitHubMCPHub"]
    CH["ClawHubSkillRegistry"] --> CH_Hub["ClawSkillHub"]
    
    GH_Hub -->|"render_mcp()"| MCP_Rec["MCPRecord"]
    CH_Hub -->|"download()"| Skill_Rec["SkillRecord"]
    
    MCP_Rec -->|"add_mcp()"| WS["LocalWorkspaceManager"]
    Skill_Rec -->|"add_skill()"| WS
    
    WS --> Tools["ActivatedToolsAndMCPs"]
```
标题：从注册表到工作区的数据流
来源：[src/agentscope/app/hub/_mcp/_github_hub.py:101-108]()，[src/agentscope/app/hub/_skill/_claw_hub.py:75-84]()，[src/agentscope/app/_router/_hub.py:134-203]()

## Hub 实现

### GitHubMCPHub
`GitHubMCPHub`（`src/agentscope/app/hub/_mcp/_github_hub.py`）充当 GitHub 托管的 MCP 注册表（`api.mcp.github.com`）的客户端。它处理环境变量占位符和运行时提示的映射 [src/agentscope/app/hub/_mcp/_github_hub.py:101-121]()。
*   **运行时提示**：注册表使用 `runtime_hint` 字段。`GitHubMCPHub` 将这些字段映射为本地执行命令，例如 `npx`（带 `-y`）、`uvx`、`uv`（带 `tool run`）或 `docker`（带 `run -i --rm`）[src/agentscope/app/hub/_mcp/_github_hub.py:37-42]()。
*   **占位符替换**：注册表将密钥占位符写为 `{TOKEN}`。Hub 通过 `_substitute()` 将其重写为 `${TOKEN}`，以兼容服务层渲染器使用的 `string.Template` [src/agentscope/app/hub/_mcp/_github_hub.py:31-33]()，[src/agentscope/app/hub/_mcp/_github_hub.py:45-62]()。
*   **输入模式生成**：注册表变量定义（密钥、选项、默认值）通过 `_inputs_schema()` 转换为标准 JSON Schema，用于前端表单渲染 [src/agentscope/app/hub/_mcp/_github_hub.py:82-98]()。

来源：[src/agentscope/app/hub/_mcp/_github_hub.py:31-121]()

### ClawSkillHub
`ClawSkillHub`（`src/agentscope/app/hub/_skill/_claw_hub.py`）是 `clawhub.ai` 的客户端，通过轻量级异步客户端提供对大型智能体技能仓库的访问 [src/agentscope/app/hub/_skill/_claw_hub.py:75-97]()。
*   **分页**：支持用于浏览的基于游标的分页（`GET /api/v1/skills`），以及用于搜索查询的单页结果（`GET /api/v1/search`）[src/agentscope/app/hub/_skill/_claw_hub.py:14-17]()。
*   **归档下载**：使用 `httpx` 流式下载技能归档，默认块大小为 64 KiB（`DEFAULT_CHUNK_SIZE`）[src/agentscope/app/hub/_skill/_claw_hub.py:35-37]()，[src/agentscope/app/hub/_skill/_claw_hub.py:192-207]()。
*   **版本可读化**：通过 `_humanize_version` 自动将基于时间戳的版本（例如 `0.20260729.110214`）转换为可读的日期格式（`2026-07-29`）[src/agentscope/app/hub/_skill/_claw_hub.py:46-72]()。

来源：[src/agentscope/app/hub/_skill/_claw_hub.py:14-97]()

## 服务层与 API

Hub 系统通过 `src/agentscope/app/_router/_hub.py` 中的 `hub_router` 暴露，为 Web UI 提供浏览和安装资源的端点 [src/agentscope/app/_router/_hub.py:34-34]()。

### MCP 卡片渲染与安装
当用户安装 MCP 卡片时，`render_mcp` 工具（`src/agentscope/app/_service/_mcp_render.py`）会将 `MCPCard` 模板和用户提供的值转换为可连接的 `MCPClient` [src/agentscope/app/_service/_mcp_render.py:103-127]()。
*   **`render_mcp(card, values, name)`**：执行 JSON Schema 验证、填充占位符，并处理可选环境变量 [src/agentscope/app/_service/_mcp_render.py:103-127]()。
*   **占位符逻辑**：使用 `string.Template.safe_substitute`。如果用户 `values` 中缺少已声明的占位符，则会抛出 `MCPRenderError` [src/agentscope/app/_service/_mcp_render.py:12-18]()，[src/agentscope/app/_service/_mcp_render.py:153-158]()。
*   **可选环境变量省略**：如果可选环境变量占位符未填写，则该特定键会从 `env` 字典中省略，而不是导致安装失败 [src/agentscope/app/_service/_mcp_render.py:32-55]()。

来源：[src/agentscope/app/_service/_mcp_render.py:12-168]()

### API 端点
*   **`GET /hub/mcp` / `GET /hub/skill`**：列出系统中注册的可用 Hub 提供方 [src/agentscope/app/_router/_hub.py:92-97]()，[src/agentscope/app/_router/_hub.py:211-216]()。
*   **`GET /hub/mcp/{hub_id}/cards`**：在特定 Hub 内浏览 MCP 资源，支持可选搜索查询 `q` 和分页 `cursor` [src/agentscope/app/_router/_hub.py:100-112]()。
*   **`POST /hub/mcp/{hub_id}/cards/{card_id}/install`**：将 MCP 资源作为 `MCPRecord` 持久化到用户资源库中 [src/agentscope/app/_router/_hub.py:134-203]()。
*   **`POST /hub/skill/{hub_id}/cards/{card_id}/install`**：下载技能并将其作为 `SkillRecord` 持久化到用户资源库中 [src/agentscope/app/_router/_hub.py:252-303]()。

来源：[src/agentscope/app/_router/_hub.py:92-303]()

## 资源安装流程

安装流程将用户级 Web UI 交互连接到后端存储和工作区执行实体。

```mermaid
sequenceDiagram
    participant UI as "InstallMCPDialog"
    participant Hub as "hub_router"
    participant Render as "render_mcp"
    participant Storage as "RedisStorage"
    participant WS as "LocalWorkspaceManager"

    UI->>Hub: "install_mcp(hub_id, card_id, body)"
    Hub->>Render: "render_mcp(card, values)"
    Render-->>Hub: "MCPClient"
    Hub->>Storage: "upsert_mcp(user_id, record)"
    Storage-->>UI: "201 Created"
    
    Note over UI,WS: "Session Activation"
    UI->>WS: "add_mcp(mcp_client)"
    WS->>WS: "Spawn gateway / transport"
```
标题：安装时序
来源：[examples/web_ui/frontend/src/components/dialog/InstallMCPDialog.tsx:61-94]()，[src/agentscope/app/_service/_mcp_render.py:103-127]()，[src/agentscope/app/_router/_hub.py:134-203]()

## 实现细节

### ClawHub 卡片映射
`ClawSkillHub` 执行大量映射，以将上游数据规范化为 `SkillCard` 对象：
*   **作者/图标**：从 `owner` 或 `native.owner` 字段中提取 [tests/hub_claw_test.py:79-98]()。
*   **ID**：卡片 ID 以所有者为范围（例如 `runware/music`），以防止冲突 [tests/hub_claw_test.py:112-147]()。

来源：[tests/hub_claw_test.py:79-147]()

### 前端组件
*   **`InstallMCPDialog`**：从 `SchemaForm` 收集答案。编辑时，它仅向服务器发送已填写的字段，以避免用空白覆盖现有密钥 [examples/web_ui/frontend/src/components/dialog/InstallMCPDialog.tsx:44-94]()。
*   **`hub_router` 工具**：内部 `_pick_hub` 函数确保请求的 Hub ID 在尝试操作前存在，否则抛出 `404 NOT FOUND` [src/agentscope/app/_router/_hub.py:39-62]()。

来源：[examples/web_ui/frontend/src/components/dialog/InstallMCPDialog.tsx:44-94]()，[src/agentscope/app/_router/_hub.py:39-62]()

### 数据持久化
已安装的资源会流入由 `StorageBase` 实现管理的用户级资源库。
*   **`MCPRecord`**：存储渲染后的 `MCPClient` 配置以及源标识符，以跟踪来源和版本 [src/agentscope/app/storage/_model.py:176-189]()。
*   **`SkillRecord`**：存储技能名称、描述以及用户存储区域中已下载归档的本地路径 [src/agentscope/app/storage/_model.py:206-218]()。

来源：[src/agentscope/app/storage/_model.py:176-218]()

---

---

<!-- 6.7 -->
# 6.7 通道系统
AgentScope 2.0 中的通道系统提供了一个可用于生产环境的框架，用于将多智能体应用与外部即时通讯（IM）平台（例如飞书/Lark、Discord 和钉钉）桥接。它将入站消息和交互式 UI 事件规范化为标准 AgentScope 数据结构（`ChannelEvent`、`ChannelConfirmationResultEvent`），通过 `RoutingConfig` 和 `ChannelBinding` 管理会话映射与路由绑定，并使用解耦的流/客户端机制将智能体执行事件流式传回平台客户端。

来源：[src/agentscope/app/channel/_base.py:1-14]()，[src/agentscope/app/channel/_gateway.py:1-18]()

---

## 核心抽象与数据模型

所有通道集成都继承 `src/agentscope/app/channel/_base.py` 中定义的 `ChannelBase` 抽象基类 [src/agentscope/app/channel/_base.py:17-200]()。该架构将长连接管理与有状态智能体执行清晰分离，使平台集成代码能够在隔离的工作进程中运行，或跨分布式集群节点扩展。

*   **`ChannelBase`**：抽象基类，定义连接生命周期（`start_listening`、`aclose`）、配置验证模型（`Credentials` 和 `Config`）以及响应投递钩子（`send_response`）[src/agentscope/app/channel/_base.py:17-200]()。
*   **`ChannelEvent`**：规范化后的入站载荷，封装统一内容块（`TextBlock`、`DataBlock`）、用户 ID（`channel_user_id`）、聊天 ID（`chat_id`）和平台元数据 [src/agentscope/app/channel/_base.py:57-106]()。
*   **`ChannelConfirmationResultEvent`**：规范化来自消息卡片的入站人机协同（HITL）按钮点击或审批决策，将审批路由回挂起的智能体运行 [src/agentscope/app/channel/_base.py:107-143]()。
*   **`ChannelStatus` 与 `ChannelHeartbeat`**：跟踪实时连接健康状况（`stopped`、`connecting`、`connected`、`retrying`、`failed`），并向 `MessageBus` 发布具有定义生存时间（`LIVENESS_TTL_SECS`）的周期性存活报告 [src/agentscope/app/channel/_base.py:144-185]()。
*   **`ChannelCapability`**：声明平台渲染能力（文本、Markdown、图像、文件、交互式组件、流式传输）[src/agentscope/app/channel/_base.py:190-200]()。

**图：入站处理与生命周期架构**
```mermaid
graph TD
    subgraph "Natural-Language-Space"
        User["UserMessageOrClick"]
    end

    subgraph "Platform-Gateway-Space"
        Webhook["WebhookOrWebSocket"]
        Dispatcher["ChannelLifecycleDispatcher"]
        Gateway["ChannelGateway"]
    end

    subgraph "Code-Entity-Space"
        Bus["InMemoryMessageBus"]
        Service["ChannelService"]
        Router["_router/_channel.py"]
        Clients["ChannelClients"]
    end

    subgraph "Execution-Space"
        Agent["AgentReActLoop"]
    end

    User --> Webhook
    Webhook -- "InboundEvent" --> Dispatcher
    Dispatcher -- "start_listening(gateway.process)" --> Gateway
    Gateway -- "process(ChannelEvent)" --> Bus
    Gateway -- "enqueue_run_trigger()" --> Bus
    Bus -- "MessageBusKeys.run_trigger" --> Agent
    Agent -- "AgentEvent stream" --> Clients
    Clients -- "send_response(ChannelEvent, AgentEvent stream)" --> Webhook
    Webhook -- "OutboundMessage" --> User

    Router -- "CRUDOperations" --> Service
    Service -- "notify(channel_id)" --> Dispatcher
```
来源：[src/agentscope/app/channel/_dispatcher.py:54-126]()，[src/agentscope/app/channel/_gateway.py:15-30]()，[src/agentscope/app/channel/_base.py:57-143]()，[src/agentscope/app/_service/_channel.py:99]()

---

## 路由、网关与会话映射

`ChannelGateway`（`src/agentscope/app/channel/_gateway.py`）协调入站处理，将平台事件与路由规则匹配，并派生内部会话 [src/agentscope/app/channel/_gateway.py:46-181]()。

*   **路由与绑定**：使用平台属性或通配符（`*`）将入站事件与 `RoutingConfig` 和 `ChannelBinding` 规则匹配，以解析目标智能体 ID [tests/channel_gateway_test.py:29]()。
*   **会话派生**：将平台聊天标识符（`chat_id`）映射到内部智能体会话，从而按聊天或按聊天用户隔离对话 [src/agentscope/app/channel/_gateway.py:46-180]()。
*   **卡片点击恢复**：当 `ChannelConfirmationResultEvent` 到达时，网关匹配 `tool_call_id`，并通过 `resume_after_decision` 恢复等待中的会话 [src/agentscope/app/channel/_gateway.py:88-181]()。
*   **`ChannelOrigin`**：通过通道创建的会话会记录其来源参数（`ChannelOrigin`），以确保即使在后台上触发或定时唤醒时，回复也能被正确路由回去 [src/agentscope/app/storage/_model/_session.py:44-69]()。

来源：[src/agentscope/app/channel/_gateway.py:46-181]()，[src/agentscope/app/channel/_base.py:107-143]()，[src/agentscope/app/storage/_model/_session.py:44-69]()

---

## 通道生命周期、服务与客户端工厂

管理操作和连接生命周期被划分到无状态 CRUD 服务、节点级调度器和无连接客户端工厂之间。

*   **`ChannelService`**：无状态 CRUD 提供方（`src/agentscope/app/_service/_channel.py`），处理数据库写入、机器人 ID 唯一性检查 [src/agentscope/app/_service/_channel.py:69-81]()，并通过 `MessageBus` 广播生命周期通知事件 [src/agentscope/app/_service/_channel.py:99]()。
*   **`ChannelLifecycleDispatcher`**：按节点将本地通道进程实例与存储记录进行对账（`src/agentscope/app/channel/_dispatcher.py`），为 `start_listening` 生成后台任务，并发布心跳存活状态 [src/agentscope/app/channel/_dispatcher.py:81-98]()。
*   **`ChannelClients`**：工厂，提供无连接通道封装（`src/agentscope/app/channel/_clients.py`），供需要投递出站响应或运行平台工具而无需持有持久 WebSocket 连接的 API 副本或工作进程使用 [tests/channel_clients_test.py:130-195]()。
*   **Channel Stream**：管理智能体事件流（`AgentEvent`）到平台特定消息块或数据块的格式化与流式渲染（`src/agentscope/app/channel/_stream.py`）。

来源：[src/agentscope/app/_service/_channel.py:24-191]()，[src/agentscope/app/channel/_dispatcher.py:54-180]()，[tests/channel_clients_test.py:130-195]()，[src/agentscope/app/channel/_clients.py]()

---

## 平台实现

### 钉钉通道集成
`DingTalkChannel`（`src/agentscope/app/channel/_dingtalk/_channel.py`）使用官方钉钉 Stream SDK 实现持久 WebSocket 连接，并结合轻量级 `_DingTalkOpenAPI` 客户端（`src/agentscope/app/channel/_dingtalk/_openapi.py`）进行媒体下载、上传和卡片渲染 [src/agentscope/app/channel/_dingtalk/_channel.py:83-190]()。

*   **交互式审批卡片**：使用结构化卡片布局（`_card.py`）和跟踪 ID 来管理工具审批工作流 [src/agentscope/app/channel/_dingtalk/_card.py]()
*   **平台工具**：暴露由 OpenAPI 支持的工具（例如 wiki 工作区/节点列表与文档读取），让智能体与钉钉企业知识库交互 [src/agentscope/app/channel/_dingtalk/_openapi.py:31-82]()。

**图：钉钉工具与卡片执行流程**
```mermaid
graph TD
    subgraph "Natural-Language-Space"
        User["UserMessageOrApprovalClick"]
    end

    subgraph "Platform-Gateway-Space"
        Stream["DingTalkStreamSDK"]
        Callback["_parse_card_callback()"]
        OpenAPI["_DingTalkOpenAPI"]
    end

    subgraph "Code-Entity-Space"
        Channel["DingTalkChannel"]
        Gateway["ChannelGateway"]
    end

    subgraph "Execution-Space"
        Agent["AgentReActLoop"]
    end

    User -- "Message" --> Stream
    Stream -- "WebSocketInbound" --> Channel
    Channel -- "ChannelEvent" --> Gateway
    Gateway -- "process(ChannelEvent)" --> Agent
    Agent -- "ToolCall(WikiTool)" --> OpenAPI
    OpenAPI -- "OpenAPIHttpCall" --> Stream
    Stream -- "CardToUser" --> User
    User -- "ClickApprovalButton" --> Stream
    Stream -- "CardCallback" --> Callback
    Callback -- "ChannelConfirmationResultEvent" --> Channel
    Channel -- "ChannelConfirmationResultEvent" --> Gateway
    Gateway -- "resume_after_decision()" --> Agent
```
来源：[src/agentscope/app/channel/_dingtalk/_channel.py:83-190]()，[src/agentscope/app/channel/_dingtalk/_openapi.py:31-82]()，[tests/channel_dingtalk_test.py:132-227]()，[src/agentscope/app/channel/_dingtalk/_card.py]()

### 飞书与 Discord 通道
*   **`FeishuChannel`**：通过 `lark_oapi` 与飞书/Lark 开放平台 Webhook 和事件订阅集成，为审批流程转换交互式消息卡片，并处理多模态图像/文件附件 [src/agentscope/app/channel/_feishu/_channel.py:91-175]()。
*   **`DiscordChannel`**：通过 `discord.py` 网关客户端连接，将 Discord 消息事件和按钮交互映射为统一的 `ChannelEvent` 和 `ChannelConfirmationResultEvent` 流 [src/agentscope/app/channel/_discord/_channel.py]() [src/agentscope/app/channel/_base.py:57-143]()。

来源：[src/agentscope/app/channel/_feishu/_channel.py:91-175]()，[src/agentscope/app/channel/_discord/_channel.py]()，[src/agentscope/app/channel/_base.py:57-143]()

---

## 通道路由器与进程外工作进程

通道系统通过 `channel_router` 暴露管理控制，并支持进程外执行。

*   **API 端点（`channel_router`）**：提供 CRUD 端点（`POST /channels/`、`GET /channels/{id}`、`PATCH /channels/{id}`、`DELETE /channels/{id}`）、存活状态检查和通道类型发现 [src/agentscope/app/_router/_channel.py]() [src/agentscope/app/channel/_errors.py]()。
*   **通道工作进程（`run_channel_worker`）**：生产部署可以在专用工作进程中运行通道适配器，将长连接 WebSocket 与无状态 FastAPI 应用副本分离 [src/agentscope/app/channel/worker/__init__.py]() [src/agentscope/app/channel/_dispatcher.py:54-126]()。

来源：[src/agentscope/app/_router/_schema/_channel.py]()，[src/agentscope/app/channel/worker/__init__.py]()，[src/agentscope/app/_router/_channel.py]()，[src/agentscope/app/channel/_dispatcher.py:54-126]()

---

---

<!-- 6.8 -->
# 6.8 资源访问策略
本节旨在记录 AgentScope 2.0 中的**资源访问策略（Resource Access Policy）**系统，该系统提供了一种结构化机制，用于在多租户环境中实现跨所有者资源共享。虽然底层存储层（例如 `RedisStorage` [src/agentscope/app/storage/_redis_storage.py:53-55]() 或 `AsyncSQLAlchemyStorage` [src/agentscope/app/storage/_sql/_storage.py:90-91]()）默认严格按所有者隔离，但访问策略层允许应用为特定资源（如凭据、智能体和知识库）向外部用户（查看者）授予 `READ` 或 `EDIT` 权限。

来源：[src/agentscope/app/storage/_redis_storage.py:53-55]()，[src/agentscope/app/storage/_sql/_storage.py:90-91]()

---

## 核心抽象

系统建立在一组原语之上，这些原语在 `ResourceAccessPolicyBase` 及相关类中将身份管理与资源存储解耦 [src/agentscope/app/access/_policy.py:11-163]()。

### 资源原语
- **`ResourceKind`**：枚举，定义可共享实体的类型：`CREDENTIAL`、`AGENT` 和 `KNOWLEDGE_BASE` [src/agentscope/app/access/_policy.py:11-30]()。
- **`ResourcePermission`**：定义访问级别。`READ` 允许查看和运行时使用，而 `EDIT` 授予变更权（相当于共同所有权）[src/agentscope/app/access/_policy.py:32-50]()。
- **`ResourceRef`**：轻量级模型，使用 `(owner_id, resource_id)` 元组指向特定资源，并携带特定权限级别 [src/agentscope/app/access/_policy.py:51-77]()。

### 策略基类
`ResourceAccessPolicyBase` 是一个抽象类，应用必须实现它以定义共享逻辑。它本身不存储共享记录，而是充当服务层查询的判定源（oracle）[src/agentscope/app/access/_policy.py:79-88]()。

| 方法 | 描述 |
| :--- | :--- |
| `list_accessible` | 返回给定查看者和资源类型的 `ResourceRef` 对象列表 [src/agentscope/app/access/_policy.py:91-112]()。 |
| `can_edit` | 检查查看者是否具有变更权。默认实现检查查看者是否为所有者，或者是否拥有带 `EDIT` 权限的 `ResourceRef` [src/agentscope/app/access/_policy.py:114-150]()。 |

来源：[src/agentscope/app/access/_policy.py:11-150]()

---

## 系统集成与数据流

`ResourceAccessService` 充当**访问策略**与**存储层**（`StorageBase` [src/agentscope/app/storage/_base.py:29-30]()，由 `RedisStorage` [src/agentscope/app/storage/_redis_storage.py:53-55]() 和 `AsyncSQLAlchemyStorage` [src/agentscope/app/storage/_sql/_storage.py:90-91]() 实现）之间的编排器。它提供视图（views），这些视图是存储记录的查看者相对投影，并包含一个 `editable` 标志 [src/agentscope/app/_service/_access.py:32-44]()。

### 自然语言到代码实体的解析流程

标题：“自然语言到代码实体的解析流程”

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserRequest["\"Can I see Alice's Agent?\""]
    end

    subgraph "CodeEntitySpace"
        Router["agent_router"]
        RAS["ResourceAccessService"]
        Policy["ResourceAccessPolicyBase"]
        Storage["StorageBase"]
        
        Router -- "\"list_resource(viewer_id, kind)\"" --> RAS
        RAS -- "\"list_accessible(viewer_id, kind)\"" --> Policy
        RAS -- "\"get_agent(owner_id, agent_id)\"" --> Storage
        RAS -- "\"Returns AgentView with .editable\"" --> Router
    end

    UserRequest -.-> Router
```
来源：[src/agentscope/app/_service/_access.py:193-210]()，[tests/storage_redis_test.py:140-148]()

### 数据脱敏与安全
`ResourceAccessService` 的一项关键安全功能是凭据处理。当凭据以 `READ` 访问权限共享时：
1.  **API 视图**：`CredentialView` 会遮蔽敏感的 `data` 字段，仅保留 `type` 和 `name` 等元数据，以防止泄露到前端 [src/agentscope/app/_service/_access.py:47-61]()。
2.  **运行时解析**：`resolve_credential` 返回完整记录，但它旨在供构造模型时内部使用，而不是通过 REST 端点暴露 [src/agentscope/app/_service/_access.py:325-340]()。

来源：[src/agentscope/app/_service/_access.py:47-61]()，[src/agentscope/app/_service/_access.py:325-340]()

### 资源解析与共享逻辑流程

标题：“资源解析与共享逻辑流程”

```mermaid
flowchart TD
    subgraph "NaturalLanguageSpace"
        Prompt["\"Share my credential with team\""]
    end

    subgraph "CodeEntitySpace"
        Start["ResourceAccessService.list_resource"]
        GetOwn["StorageBase.list_own"]
        GetShared["ResourceAccessPolicyBase.list_accessible"]
        
        Start --> GetOwn
        Start --> GetShared
        
        GetOwn --> BuildViews1["Build Views editable=True"]
        GetShared --> ResolveRefs["Fetch Records from Storage"]
        
        ResolveRefs --> FilterTeam["Filter out AgentRecord.source == 'team'"]
        FilterTeam --> BuildViews2["Build Views editable=ref.permission == EDIT"]
        
        BuildViews1 --> Merge["Merge and Deduplicate"]
        BuildViews2 --> Merge
        Merge --> End["Return list[View]"]
    end

    Prompt -.-> Start
```
来源：[src/agentscope/app/_service/_access.py:211-255]()，[tests/storage_sql_test.py:214-220]()

---

## 默认行为与安全性

AgentScope 2.0 默认采用 **Deny-All（全部拒绝）** 姿态，以确保向后兼容性和安全性。

- **`DenyAllResourceAccessPolicy`**：策略的默认实现。对于所有 `list_accessible` 调用，它返回空列表 [src/agentscope/app/access/_policy.py:153-163]()，这也可在单元测试中验证 [tests/storage_redis_test.py:140-148]()。如果未提供其他策略，`create_app` 中默认使用此策略。
- **团队智能体隔离**：作为团队一部分创建的智能体（其中 `source == "team"`）在 `list_resource` 中会被明确排除在共享结果之外。这确保内部工作者智能体不会泄露到用户的主要智能体列表中 [src/agentscope/app/_service/_access.py:236-240]()。
- **知识库扁平化**：`KnowledgeBaseView` 使用名为 `_lift_data_payload` 的模型验证器，将 `KnowledgeBaseRecord` 中嵌套的 `data` 载荷扁平化为面向 API 使用者的顶层传输格式 [src/agentscope/app/_service/_access.py:155-182]()。这确保 `name`、`description` 和 `embedding_model_config` 可在 JSON 响应根级别访问 [src/agentscope/app/_service/_access.py:81-153]()。

来源：[src/agentscope/app/access/_policy.py:153-163]()，[src/agentscope/app/_service/_access.py:155-182]()，[src/agentscope/app/_service/_access.py:236-240]()，[tests/storage_redis_test.py:140-148]()

---

## 多租户共享集成

资源访问策略在实现多租户共享方面发挥着关键作用，特别是对于 `AgentInvite` 等团队工具。

### `AgentInvite` 与资源访问
`AgentInvite` 允许领导者智能体将预先存在的、用户拥有的智能体借用至其团队中 [src/agentscope/app/_tool/_agent_invite.py:2-16]()。此过程依赖 `ResourceAccessService` 来确定当前用户可以邀请哪些智能体。

1.  **可邀请池**：当 `AgentInvite` 工具附加到领导者的工具包时（通过 `get_toolkit` [src/agentscope/app/_service/_toolkit.py:58-134]()），会调用 `ResourceAccessService.list_resource` 构建可邀请智能体的快照 [src/agentscope/app/_service/_toolkit.py:250-254]()。
2.  **策略执行**：`list_resource` 查询已配置的 `ResourceAccessPolicyBase`（例如测试中的 `_SharedAgentPolicy` [tests/service_team_tools_test.py:114-136]()），以识别当前用户可以访问和邀请的智能体。
3.  **智能体记录保留**：与使用 `AgentCreate` 创建的智能体（会随团队一起删除）不同，被邀请智能体的底层 `AgentRecord` 在团队解散后会保留，仅清理借用的会话 [src/agentscope/app/_tool/_agent_invite.py:12-16]()，[src/agentscope/app/storage/_model/_team.py:45-54]()。这反映在 `TeamMember.role` 中，其值可以是 `"created"` 或 `"invited"` [src/agentscope/app/storage/_model/_team.py:45-54]()。

### `AgentCreate` 与权限
`AgentCreate` 将新的工作者智能体生成到团队中 [src/agentscope/app/_tool/_agent_create.py:2-3]()。此新智能体的权限派生自 `SubAgentTemplate` [src/agentscope/app/_types.py:114-174]()。

- **权限上下文继承**：`_merge_leader_permissions` [src/agentscope/app/_tool/_agent_create.py:67-112]() 合并模板的 `PermissionContext` 与领导者的运行时 `PermissionContext`。这样可以灵活控制工作者的能力：
    - `override_leader_mode`：决定模板的权限模式是否覆盖领导者的权限模式 [src/agentscope/app/_tool/_agent_create.py:94-95]()。
    - `extend_leader_permission_rules`：将领导者的权限规则追加到模板规则之后 [src/agentscope/app/_tool/_agent_create.py:104-110]()。
    - `extend_leader_working_directories`：将领导者的工作目录合并到工作者的上下文中 [src/agentscope/app/_tool/_agent_create.py:97-102]()。

### 团队工具权限
所有团队工具（`TeamCreate`、`AgentCreate`、`AgentInvite`、`TeamSay`、`TeamDelete`）都继承自 `_TeamToolBase` [src/agentscope/app/_tool/_team_tool_base.py:22-25]()。这些工具在 `check_permissions` 方法中会无条件允许自身 [src/agentscope/app/_tool/_team_tool_base.py:134-155]()。哪些团队工具可供智能体使用，实际由 `get_toolkit` 中的工具包装配阶段根据会话的团队角色（领导者与工作者）进行门控 [src/agentscope/app/_tool/__init__.py:13-32]()。

来源：[src/agentscope/app/_tool/_agent_invite.py:2-16]()，[src/agentscope/app/_tool/_agent_create.py:2-3]()，[src/agentscope/app/_tool/_agent_create.py:67-112]()，[src/agentscope/app/_tool/__init__.py:13-32]()，[src/agentscope/app/_tool/_team_tool_base.py:22-25]()，[src/agentscope/app/_tool/_team_tool_base.py:134-155]()，[src/agentscope/app/_service/_toolkit.py:58-134]()，[src/agentscope/app/_service/_toolkit.py:250-254]()，[src/agentscope/app/_types.py:114-174]()，[src/agentscope/app/storage/_model/_team.py:45-54]()，[tests/service_team_tools_test.py:114-136]()

---

## 验证模式

系统使用展示常见实现模式的测试套件进行验证：

1.  **共享策略**：演示为智能体和凭据的特定硬编码资源 ID 授予 `READ` 访问权限 [tests/storage_redis_test.py:140-148]()。
2.  **编辑策略**：演示授予 `EDIT` 访问权限，使查看者能够通过特定智能体的变更检查。
3.  **所有者检查**：验证基础策略保留所有者隔离行为，除非显式覆盖 [tests/storage_redis_test.py:140-148]()。

### 与存储后端集成
存储层（`RedisStorage` [src/agentscope/app/storage/_redis_storage.py:53-55]() 和 `AsyncSQLAlchemyStorage` [src/agentscope/app/storage/_sql/_storage.py:90-91]()）在数据库查询级别强制执行严格的所有者作用域（例如 `list_credentials(user_id)` [src/agentscope/app/storage/_base.py:68-78]()，`list_agents`、`list_knowledge_bases`）。`ResourceAccessService` 在 `ResourceAccessPolicyBase` 授予跨所有者引用时，通过编排多所有者获取来桥接多租户共享。

来源：[tests/storage_redis_test.py:140-148]()，[src/agentscope/app/access/_policy.py:79-112]()，[src/agentscope/app/storage/_base.py:68-78]()

---

---

<!-- 7 -->
# 7 可观测性
本页从高层概览 AgentScope 的监控与链路追踪能力。AgentScope 使用 OpenTelemetry（OTel）在分布式环境中跟踪智能体执行流程、调试推理循环并分析模型性能 [src/agentscope/middleware/_tracing/_trace.py:117-132]()。

深入的技术细节请参阅子页面：
- [OpenTelemetry 集成](#7.1) —— 链路追踪初始化、OTLP 配置、属性映射与语义约定。
- [追踪中间件与装饰器](#7.2) —— 中间件挂载点、辅助工具，以及自定义组件的埋点。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132]`, `[src/agentscope/middleware/_tracing/_attributes.py:8-154]`

## 可观测性子系统概览

AgentScope 的可观测性层依赖一套非侵入式中间件架构，它能够在不修改智能体核心逻辑的前提下采集执行指标。该子系统围绕标准化的 OpenTelemetry GenAI 语义约定构建 [src/agentscope/middleware/_tracing/_attributes.py:8-154]()，并通过 `TracingMiddleware` 将内部消息结构转换为可导出的遥测 span [src/agentscope/middleware/_tracing/_trace.py:117-132]()。

Title: "链路追踪组件架构"
```mermaid
graph TB
    subgraph "Natural_Language_Space"
        AgentReply["AgentReply"]
        ModelInteraction["ModelInteraction"]
        ToolExecution["ToolExecution"]
    end

    subgraph "Code_Entity_Space"
        TracingMiddleware["TracingMiddleware:_trace.py"]
        GetTracer["_setup.py:_get_tracer"]
        GetAttrs["_extractor.py:_get_llm_request_attributes"]
        ConvertPart["_converter.py:_convert_block_to_part"]
    end

    subgraph "OpenTelemetry_SDK"
        TracerProvider["TracerProvider"]
        Span["Span"]
    end

    AgentReply -- "on_reply" --> TracingMiddleware
    ModelInteraction -- "on_model_call" --> TracingMiddleware
    ToolExecution -- "on_acting" --> TracingMiddleware
    TracingMiddleware -- "calls" --> GetTracer
    TracingMiddleware -- "calls" --> GetAttrs
    GetAttrs -- "calls" --> ConvertPart
    TracingMiddleware -- "interacts" --> TracerProvider
    TracerProvider -- "yields" --> Span
```
Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132]`, `[src/agentscope/middleware/_tracing/_setup.py:11-19]`, `[src/agentscope/middleware/_tracing/_extractor.py:170-190]`, `[src/agentscope/middleware/_tracing/_converter.py:63-121]`

## OpenTelemetry 集成

OpenTelemetry 集成标准化了智能体运行、模型调用和工具执行被序列化为遥测数据的方式。它将内部配置值和提供方端点（例如 DashScope、OpenAI、Anthropic 和 Volcengine）映射到 `SpanAttributes` 中定义的标准 GenAI span 属性 [src/agentscope/middleware/_tracing/_attributes.py:8-154]()。`_extractor.py` 模块包含了从模型实例推导提供方名称的逻辑，其中对基于 `base_url` 的 OpenAI 兼容 API 有特殊处理 [src/agentscope/middleware/_tracing/_extractor.py:70-105]()。

关于链路追踪初始化（`_setup.py`）、OTLP 配置、后端集成、span 属性映射（`_converter.py`）、语义约定（`_attributes.py`）以及上下文传播（`_extractor.py`）的详细信息，请参阅 [OpenTelemetry 集成](#7.1)。

Sources: `[src/agentscope/middleware/_tracing/_setup.py:11-19]`, `[src/agentscope/middleware/_tracing/_extractor.py:69-105]`, `[src/agentscope/middleware/_tracing/_attributes.py:8-154]`

## 追踪中间件与装饰器

追踪通过 `TracingMiddleware` 注入执行流水线 [src/agentscope/middleware/_tracing/_trace.py:117-132]()，它挂接到 `on_reply`、`on_model_call` 和 `on_acting` 等关键生命周期事件。它负责流式响应的异步生成器包装 [src/agentscope/middleware/_tracing/_trace.py:86-110]()、错误记录，以及跨异步边界的状态码传播。该中间件还会为外部执行的工具或需要人机协同（HITL）确认的工具创建合成的 `execute_tool` span [src/agentscope/middleware/_tracing/_trace.py:173-198]()。

关于 `_trace.py` 中间件机制、辅助工具以及自定义组件埋点的详细信息，请参阅 [追踪中间件与装饰器](#7.2)。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132]`, `[src/agentscope/middleware/_tracing/_utils.py:60-79]`, `[src/agentscope/middleware/_tracing/_trace.py:86-110]`, `[src/agentscope/middleware/_tracing/_trace.py:173-198]`

## 代码实体映射

下表概括了高层可观测性概念与底层代码库实体之间的映射关系。

Title: "可观测性映射（自然语言空间到代码空间）"
```mermaid
graph LR
    subgraph "Natural_Language_Space"
        AgentReply["AgentReply"]
        ModelCall["ModelCall"]
        ToolExecution["ToolExecution"]
        ContextConversion["ContextConversion"]
        ProviderIdentification["ProviderIdentification"]
    end

    subgraph "Code_Entity_Space"
        OnReply["TracingMiddleware.on_reply:_trace.py"]
        OnModelCall["TracingMiddleware.on_model_call:_trace.py"]
        OnActing["TracingMiddleware.on_acting:_trace.py"]
        ConvertBlock["_convert_block_to_part:_converter.py"]
        GetProviderName["_get_provider_name:_extractor.py"]
    end

    AgentReply --- OnReply
    ModelCall --- OnModelCall
    ToolExecution --- OnActing
    ContextConversion --- ConvertBlock
    ProviderIdentification --- GetProviderName
```
Sources: `[src/agentscope/middleware/_tracing/_trace.py:137-142]`, `[src/agentscope/middleware/_tracing/_converter.py:63-121]`, `[src/agentscope/middleware/_tracing/_extractor.py:70-105]`

## 子页面

*   **[OpenTelemetry 集成](#7.1)** —— 介绍链路追踪初始化（`_setup.py`）、OTLP 配置、支持的后端、`_converter.py` 的 span 属性映射、`_attributes.py` 的语义约定，以及 `_extractor.py` 的上下文传播。详细信息请参阅 [OpenTelemetry 集成](#7.1)。
*   **[追踪中间件与装饰器](#7.2)** —— 讲解 `_trace.py` 中间件、辅助工具、链路追踪如何挂接到中间件挂载点，以及如何为自定义组件埋点。详细信息请参阅 [追踪中间件与装饰器](#7.2)。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132]`, `[src/agentscope/middleware/_tracing/_setup.py:11-19]`

---

---

<!-- 7.1 -->
# 7.1 OpenTelemetry 集成
## 目的与范围
本页介绍 AgentScope 2.0 中的 OpenTelemetry（OTel）集成，详细说明链路追踪初始化（`_setup.py`）、OTLP 配置、支持的后端、通过 `_converter.py` 进行的 span 属性映射、`_attributes.py` 中的语义约定，以及通过 `_extractor.py` 实现的上下文传播 [src/agentscope/middleware/_tracing/_trace.py:116-131]()。它为在智能体、模型、工具和格式化器之间捕获执行流程提供了技术参考。

Sources: [src/agentscope/middleware/_tracing/_trace.py:116-131]()

---

## 链路追踪架构与初始化（`_setup.py` 与 `_trace.py`）

AgentScope 主要通过 `TracingMiddleware` 实现分布式链路追踪，该中间件挂接到智能体回复、模型调用和工具执行的生命周期上 [src/agentscope/middleware/_tracing/_trace.py:117-132]()。

初始化与追踪器获取由 `_setup.py` 中的 `_get_tracer()` 负责，它使用框架版本获取名为 `"agentscope"` 的 OTel 追踪器 [src/agentscope/middleware/_tracing/_setup.py:11-19]()。在发出 span 之前，中间件会通过 `_check_tracing_enabled()` 检查是否有真实的 SDK `TracerProvider` 处于活动状态，从而确保在未配置链路追踪时不产生额外开销 [src/agentscope/middleware/_tracing/_trace.py:59-71]()。

### 链路追踪系统数据流与代码实体

```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        AgentReply["Agent Reply Phase"]
        ModelCall["Model Inference Phase"]
        ToolExec["Tool Execution Phase"]
    end
    
    subgraph "CodeEntitySpace"
        TM["TracingMiddleware<br/>src/agentscope/middleware/_tracing/_trace.py"]
        Extractor["_get_llm_request_attributes<br/>src/agentscope/middleware/_tracing/_extractor.py"]
        Converter["_convert_block_to_part<br/>src/agentscope/middleware/_tracing/_converter.py"]
        TracerSetup["_get_tracer<br/>src/agentscope/middleware/_tracing/_setup.py"]
    end

    AgentReply --> TM
    ModelCall --> TM
    ToolExec --> TM
    
    TM --> Extractor
    Extractor --> Converter
    TM --> TracerSetup
    TracerSetup --> Tracer["Tracer agentscope"]
    Tracer --> Span["Span"]
    Span --> Exporter["OTLPSpanExporter"]
```
Sources: [src/agentscope/middleware/_tracing/_setup.py:11-19](), [src/agentscope/middleware/_tracing/_trace.py:59-132](), [src/agentscope/middleware/_tracing/_extractor.py:1-191](), [src/agentscope/middleware/_tracing/_converter.py:1-121]()

### 关键实现机制
- **追踪器获取**：`_get_tracer()` 以正确的包版本实例化或获取 OTel 追踪器 [src/agentscope/middleware/_tracing/_setup.py:11-19]()。
- **异步生成器包装**：流式 LLM 响应由 `_trace_async_generator_wrapper()` 拦截，它在结束 span 之前从最后产出的 chunk 中捕获 token 用量和响应属性 [src/agentscope/middleware/_tracing/_trace.py:86-111]()。
- **外部执行追踪**：为外部执行的工具（例如通过 `ExternalExecutionResultEvent` 执行）生成合成的 `execute_tool` span，并标记 `AGENTSCOPE_IS_EXTERNAL_EXECUTION` [src/agentscope/middleware/_tracing/_trace.py:173-197]()。

Sources: [src/agentscope/middleware/_tracing/_setup.py:11-19](), [src/agentscope/middleware/_tracing/_trace.py:59-111](), [src/agentscope/middleware/_tracing/_trace.py:173-197]()

---

## 语义约定与支持的后端（`_attributes.py`）

AgentScope 遵循 OpenTelemetry GenAI 语义约定，并辅以针对人机协同（HITL）和缓存指标的框架专属属性 [src/agentscope/middleware/_tracing/_attributes.py:8-154]()。

### Span 属性参考
`SpanAttributes` 类定义了请求、响应、用量和智能体元数据的映射键 [src/agentscope/middleware/_tracing/_attributes.py:8-154]()。

| 属性类别 | 常量 / 键 | 说明 |
|--------------------|----------------|-------------|
| **通用** | `SpanAttributes.GEN_AI_CONVERSATION_ID` | 映射到 AgentScope 的 `session_id` [src/agentscope/middleware/_tracing/_attributes.py:12-13]()。 |
| **请求** | `SpanAttributes.GEN_AI_REQUEST_MODEL` | 调用中使用的模型名称 [src/agentscope/middleware/_tracing/_attributes.py:22-23]()。 |
| **用量** | `SpanAttributes.GEN_AI_USAGE_INPUT_TOKENS` | 输入侧的 token 用量上报 [src/agentscope/middleware/_tracing/_attributes.py:65-66]()。 |
| **缓存用量** | `SpanAttributes.AGENTSCOPE_CACHE_INPUT_TOKENS` | 从提示词缓存中读取的 token 数 [src/agentscope/middleware/_tracing/_attributes.py:107-108]()。 |
| **AgentScope 专属** | `SpanAttributes.AGENTSCOPE_REPLY_ID` | 用于归组多步 HITL 或外部执行链的唯一 ID [src/agentscope/middleware/_tracing/_attributes.py:115-121]()。 |
| **HITL/外部执行** | `SpanAttributes.AGENTSCOPE_HITL_PENDING_TOOLS` | 等待人工确认的工具的 JSON 列表 [src/agentscope/middleware/_tracing/_attributes.py:123-128]()。 |

### 支持的后端与操作名称
支持的提供方通过 `ProviderNameValues` 枚举，包括 `DASHSCOPE`、`OLLAMA`、`DEEPSEEK`、`OPENAI`、`ANTHROPIC`、`GCP_GEMINI`、`MOONSHOT`、`MINIMAX`、`VOLCENGINE`、`AZURE_AI_OPENAI` 和 `AWS_BEDROCK` [src/agentscope/middleware/_tracing/_attributes.py:168-202]()。

span 被分为三种核心操作名称（`OperationNameValues`）：
- `chat`：LLM 模型交互 [src/agentscope/middleware/_tracing/_attributes.py:158-159]()。
- `invoke_agent`：高层的智能体 `reply` 执行 [src/agentscope/middleware/_tracing/_attributes.py:161-162]()。
- `execute_tool`：工具/函数执行 [src/agentscope/middleware/_tracing/_attributes.py:164-165]()。

Sources: [src/agentscope/middleware/_tracing/_attributes.py:8-202]()

---

## 属性映射与上下文传播（`_extractor.py`）

`_extractor.py` 模块从智能体、模型和工具中提取元数据，并将其映射为 OTel GenAI 属性 [src/agentscope/middleware/_tracing/_extractor.py:1-191]()。

### 关键提取函数
- **提供方解析**：`_get_provider_name()` 根据 `ChatModelBase` 实例的类名确定 LLM 提供方，并检查凭据中 `base_url` 的片段（例如 `api.openai.com`、`dashscope`、`generativelanguage.googleapis.com`），以便正确归属 OpenAI 兼容 API [src/agentscope/middleware/_tracing/_extractor.py:67-104]()。
- **工具定义序列化**：`_get_tool_definitions()` 将嵌套的工具 schema 转换为扁平、符合 OTel GenAI 规范的工具定义字符串 [src/agentscope/middleware/_tracing/_extractor.py:106-166]()。
- **通用属性**：`_get_common_attributes()` 将会话标识（`session_id`）注入 span 属性 [src/agentscope/middleware/_tracing/_extractor.py:49-64]()。

### 属性提取数据流与代码映射

```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        ProviderResolution["Provider Identification"]
        ToolSchema["Tool Definition Flattening"]
        SessionContext["Session Tracking"]
    end
    
    subgraph "CodeEntitySpace"
        ExtProv["_get_provider_name<br/>src/agentscope/middleware/_tracing/_extractor.py"]
        ExtTools["_get_tool_definitions<br/>src/agentscope/middleware/_tracing/_extractor.py"]
        ExtCommon["_get_common_attributes<br/>src/agentscope/middleware/_tracing/_extractor.py"]
        ModelInstance["ChatModelBase / Credential"]
        ToolList["tools list & tool_choice"]
        Session["session_id"]
    end

    ModelInstance --> ExtProv
    ToolList --> ExtTools
    Session --> ExtCommon
    ProviderResolution --> ExtProv
    ToolSchema --> ExtTools
    SessionContext --> ExtCommon
```
Sources: [src/agentscope/middleware/_tracing/_extractor.py:49-166]()

---

## Span 属性映射（`_converter.py`）

AgentScope 使用基于块的消息架构。`_converter.py` 模块将内部的 `ContentBlock` 子类映射为标准的 OTel GenAI part [src/agentscope/middleware/_tracing/_converter.py:1-121]()。

### 内容块转换
- `TextBlock` → `{"type": "text", "content": block.text}` [src/agentscope/middleware/_tracing/_converter.py:85-89]()。
- `ThinkingBlock` → `{"type": "reasoning", "content": block.thinking}` [src/agentscope/middleware/_tracing/_converter.py:90-94]()。
- `ToolCallBlock` → `{"type": "tool_call", "id": block.id, "name": block.name, "arguments": arguments}` [src/agentscope/middleware/_tracing/_converter.py:95-105]()。
- `ToolResultBlock` → `{"type": "tool_call_response", "id": block.id, "response": result}` [src/agentscope/middleware/_tracing/_converter.py:106-117]()。
- `DataBlock` → 通过 `_convert_media_block()` 转换为 `uri` 或 `blob` 形式的 part，并附带推导出的模态（`image`、`audio`、`video`）[src/agentscope/middleware/_tracing/_converter.py:24-61]()。

Sources: [src/agentscope/middleware/_tracing/_converter.py:24-121]()

---

---

<!-- 7.2 -->
# 7.2 追踪中间件与装饰器
本页介绍 AgentScope 2.0 中 OpenTelemetry（OTel）链路追踪的实现细节。文中详述了 `TracingMiddleware`（`[src/agentscope/middleware/_tracing/_trace.py:117-132]()`）、它如何挂接到智能体生命周期方法（`MiddlewareBase` `[src/agentscope/middleware/_base.py:13-53]()`）、辅助工具（`[src/agentscope/middleware/_tracing/_utils.py:15-87]()`）、属性提取器（`[src/agentscope/middleware/_tracing/_extractor.py:2-106]()`）以及约定（`[src/agentscope/middleware/_tracing/_attributes.py:8-154]()`）。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:117-132](), [src/agentscope/middleware/_base.py:13-53](), [src/agentscope/middleware/_tracing/_extractor.py:2-106](), [src/agentscope/middleware/_tracing/_attributes.py:8-154](), [src/agentscope/middleware/_tracing/_utils.py:15-87]()`

---

## 1. 链路追踪架构与中间件挂载点

`TracingMiddleware` 在 `MiddlewareBase` 定义的智能体生命周期的多个挂载点上拦截执行，尤其是 `on_reply`（`[src/agentscope/middleware/_tracing/_trace.py:137-142]()`）。在执行任何追踪操作之前，它会通过 `_check_tracing_enabled()` 检查是否已初始化 OTel SDK 的 `TracerProvider`（`[src/agentscope/middleware/_tracing/_trace.py:59-70]()`）。若未启用，则以最小开销直接短路到 `next_handler`（`[src/agentscope/middleware/_tracing/_trace.py:143-146]()`）。

```mermaid
graph TD
    Agent["Agent.reply()"] --> TracingMid["TracingMiddleware"]

    subgraph "MiddlewareHookPoints"
        OnReply["on_reply"]
        OnReasoning["on_reasoning"]
        OnModel["on_model_call"]
        OnActing["on_acting"]
    end

    subgraph "OpenTelemetrySDK"
        Tracer["_get_tracer()"]
        Span["otel_trace.Span"]
    end

    TracingMid --> OnReply
    TracingMid --> OnReasoning
    TracingMid --> OnModel
    TracingMid --> OnActing

    OnReply --> Tracer
    OnModel --> Tracer
    OnActing --> Tracer
    Tracer --> Span
```
*图 1：连接智能体调用与 OpenTelemetry span 的追踪中间件挂接流程。*

Sources: `[src/agentscope/middleware/_tracing/_trace.py:59-146](), [src/agentscope/middleware/_base.py:13-53]()`

---

## 2. 属性提取与语义

属性提取子系统（`[src/agentscope/middleware/_tracing/_extractor.py:2-635]()`）将 AgentScope 数据结构（例如 `ChatModelBase`、`ChatResponse`、`Msg` 和 `Toolkit`）映射到 OpenTelemetry GenAI 语义约定（`[src/agentscope/middleware/_tracing/_attributes.py:8-154]()`）。
- `_get_provider_name()` 通过检查类名，并将 `base_url` 模式与 `_BASE_URL_PROVIDER_MAP` 比对，来确定提供方（例如 `openai`、`dashscope`、`volcengine`）（`[src/agentscope/middleware/_tracing/_extractor.py:38-105]()`）。
- `_get_llm_request_attributes()` 提取 temperature、top_p、max_tokens 等参数，以及通过 `_get_tool_definitions()` 扁平化后的工具定义（`[src/agentscope/middleware/_tracing/_extractor.py:108-164](), [src/agentscope/middleware/_tracing/_extractor.py:170-191]()`）。
- `_convert_block_to_part()` 将内容块（`TextBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`、`DataBlock`）转换为标准化的 OTel GenAI part 格式（`[src/agentscope/middleware/_tracing/_converter.py:63-121]()`）。

```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        ChatModel["ChatModelBase"]
        ChatResp["ChatResponse"]
        ContentBlock["ContentBlock"]
    end

    subgraph "CodeEntitySpace"
        ProviderName["_get_provider_name()"]
        ReqAttrs["_get_llm_request_attributes()"]
        RespAttrs["_get_llm_response_attributes()"]
        PartConv["_convert_block_to_part()"]
        Attrs["SpanAttributes"]
    end

    ChatModel --> ProviderName
    ChatModel --> ReqAttrs
    ChatResp --> RespAttrs
    ContentBlock --> PartConv
    ReqAttrs --> Attrs
    RespAttrs --> Attrs
    PartConv --> Attrs
```
*图 2：将领域模型对象桥接到 OpenTelemetry 属性。*

Sources: `[src/agentscope/middleware/_tracing/_extractor.py:38-191](), [src/agentscope/middleware/_tracing/_converter.py:63-121](), [src/agentscope/middleware/_tracing/_attributes.py:8-154]()`

---

## 3. 处理外部执行与 HITL

当智能体因人机协同确认（`RequireUserConfirmEvent`）或外部工具执行（`RequireExternalExecutionEvent`）而暂停时，`TracingMiddleware` 会将待处理的工具列表捕获为属性（`AGENTSCOPE_HITL_PENDING_TOOLS`、`AGENTSCOPE_EXTERNAL_EXECUTION_PENDING_TOOLS`）（`[src/agentscope/middleware/_tracing/_attributes.py:123-137]()`）。当 `ExternalExecutionResultEvent` 等恢复事件到达时，会创建合成的 `execute_tool` span 来记录外部执行（`[src/agentscope/middleware/_tracing/_trace.py:173-197]()`）。`AGENTSCOPE_IS_EXTERNAL_EXECUTION` 属性（`[src/agentscope/middleware/_tracing/_attributes.py:147-152]()`）用于标记这些 span。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:173-197](), [src/agentscope/middleware/_tracing/_attributes.py:123-152]()`

---

## 4. 流式响应与异步生成器

对于流式 LLM 调用和工具执行，`_trace_async_generator_wrapper()` 拦截 `AsyncGenerator` 流（`[src/agentscope/middleware/_tracing/_trace.py:86-111]()`）。它遍历各个 chunk，保留最后一个 chunk 以便通过 `_get_llm_response_attributes()` 提取用量和结束原因，设置 span 状态（`StatusCode.OK`），或在发生错误时记录异常（`_set_span_error_status()`）（`[src/agentscope/middleware/_tracing/_trace.py:79-110]()`）。

Sources: `[src/agentscope/middleware/_tracing/_trace.py:79-111]()`

---

## 5. 序列化工具

`_utils.py` 模块提供 `_serialize_to_str()` 和 `_to_serializable()`，可安全地将复杂 Python 对象、Pydantic 模型、枚举和时间戳格式化为适合 OpenTelemetry span 属性的 JSON 字符串（`[src/agentscope/middleware/_tracing/_utils.py:15-87]()`）。

Sources: `[src/agentscope/middleware/_tracing/_utils.py:15-87]()`

---

## 6. 为自定义组件与中间件埋点

要为自定义智能体组件埋点或编写自定义中间件，请继承 `MiddlewareBase`（`[src/agentscope/middleware/_base.py:13-53]()`），实现所需的钩子方法（例如 `on_reasoning`、`on_acting`），并使用 `_get_tracer()`（`[src/agentscope/middleware/_tracing/_setup.py:11-19]()`）启动自定义 span 并设置语义属性。

```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        CustomOp["CustomAgentOperation"]
        AgentHook["CustomMiddlewareHook"]
    end

    subgraph "CodeEntitySpace"
        BaseClass["MiddlewareBase"]
        HookImpl["on_reasoning() / on_acting()"]
        Tracer["_get_tracer()"]
        CustomSpan["Span"]
    end

    CustomOp --> AgentHook
    AgentHook --> BaseClass
    BaseClass --> HookImpl
    HookImpl --> Tracer
    Tracer --> CustomSpan
```
*图 3：将自定义智能体操作桥接到 OpenTelemetry 埋点实体。*

Sources: `[src/agentscope/middleware/_base.py:13-53](), [src/agentscope/middleware/_tracing/_setup.py:11-19](), [src/agentscope/middleware/_tracing/_trace.py:117-132]()`

---

---

<!-- 8 -->
# 8 Web 界面（Web UI）
AgentScope Web UI 是面向智能体服务的生产级 React 配套应用。它提供了图形界面，用于管理智能体、配置模型凭据，并通过功能丰富的聊天界面与智能体会话交互。它基于 **React 19** 和 **Vite** 构建，并采用包括 **Tailwind CSS**、**Shadcn UI** 和 **Lucide**（图标库）在内的现代技术栈 [examples/web_ui/frontend/package.json:13-43](), [examples/web_ui/frontend/package.json:63-64](), [examples/web_ui/frontend/package.json:68-69](), [examples/web_ui/frontend/src/App.tsx:1-96]()。路由由 `react-router-dom` 管理，并具备健壮的路由级错误边界（`RouteError`）与多租户初始化流程 [examples/web_ui/frontend/src/App.tsx:35-66](), [examples/web_ui/frontend/src/components/error/RouteError.tsx:28-58]()。

本页旨在提供 Web UI 架构、核心功能区域，以及前端组件如何与后端智能体服务协同的高层概览。深入的技术细节请参阅下方链接的子页面。

*   [前端架构与 API 客户端](#8.1) —— React/Vite 结构、路由、API 客户端模块（`examples/web_ui/frontend/src/api/types.ts`）以及 SSE 事件消费。
*   [聊天组件与工具渲染器](#8.2) —— ChatViewport、ChatContent、ASMessageBubble、TextInput 以及工具渲染器组件。
*   [智能体与凭据管理 UI](#8.3) —— AgentDialog、SchemaForm（`examples/web_ui/frontend/src/components/form/SchemaForm.tsx`）以及凭据对话框。
*   [面板系统与工作区 UI](#8.4) —— PanelDock 布局、TaskPanel、PermissionPanel、SkillPanel 以及 MCP Hub 浏览。

Sources: [examples/web_ui/frontend/src/App.tsx:1-96](), [examples/web_ui/frontend/src/components/error/RouteError.tsx:28-58]()

### 核心功能区域

*   **聊天界面**：支持多会话的聊天界面，提供流式文本、“思考”块，以及针对工具输入和输出的专用渲染器。详细信息请参阅 [聊天组件与工具渲染器](#8.2)。
*   **智能体与团队管理**：对智能体进行 CRUD 操作，并实时可视化智能体团队，包括下钻到工作成员级别的会话 [examples/web_ui/frontend/src/api/types.ts:43-50](), [examples/web_ui/frontend/src/api/types.ts:143-149]()。
*   **模型与凭据配置**：跨不同提供方管理 API 密钥和模型参数 [examples/web_ui/frontend/src/api/types.ts:9-14]()。
*   **知识库管理**：用于创建知识库并配置会话级 RAG 设置的界面 [examples/web_ui/frontend/src/api/types.ts:162-163]()。
*   **面板系统**：灵活、可停靠的布局（`PanelDock`），可通过 `TaskPanel` 监控任务、通过 `PermissionPanel` 查看权限，以及管理工作区资源，如 MCP 服务器（`McpPanel`）与技能（`SkillPanel`）[examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209](), [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:65-72](), [examples/web_ui/frontend/src/components/panel/PermissionPanel.tsx:154-156](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88]()。详细信息请参阅 [面板系统与工作区 UI](#8.4)。
*   **Hub 浏览**：UI 提供专用页面来浏览和管理 MCP Hub（`/mcp`）与技能 Hub（`/skill`），这些 Hub 在部署时注册到服务器上 [examples/web_ui/frontend/src/App.tsx:55-58](), [examples/web_ui/frontend/src/hooks/useMCPHubs.ts:14-19](), [examples/web_ui/frontend/src/hooks/useSkillHubs.ts:14-19]()。
*   **国际化**：通过 `react-i18next` 完整支持英文和中文 [examples/web_ui/frontend/package.json:29-43]()。

Sources: [examples/web_ui/frontend/src/App.tsx:35-66](), [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209](), [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:65-72](), [examples/web_ui/frontend/src/components/panel/PermissionPanel.tsx:154-156](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88](), [examples/web_ui/frontend/src/hooks/useMCPHubs.ts:14-19](), [examples/web_ui/frontend/src/hooks/useSkillHubs.ts:14-19]()

### 系统实体映射

下图将自然语言层面的配置概念映射到 `types.ts` 中对应的 TypeScript 定义以及 React 路由结构（`App.tsx`）。

**实体关系图**
```mermaid
classDiagram
    class AgentView {
        +string id
        +AgentData data
        +boolean editable
    }
    class AgentData {
        +string name
        +string system_prompt
        +ContextConfig context_config
        +ReActConfig react_config
        +InviteConfig invite_config
    }
    class SessionRecord {
        +string id
        +string agent_id
        +SessionConfig config
        +AgentState state
        +SessionSource source
    }
    class SessionConfig {
        +string name
        +string workspace_id
        +ChatModelConfig chat_model_config
        +TTSModelConfig tts_model_config
    }
    class ChatModelConfig {
        +string type
        +string credential_id
        +string model
        +Record parameters
    }
    class RoutePaths {
        +string "/chat/:agentId?/:sessionId?/:memberId?"
        +string "/schedule"
        +string "/channel"
        +string "/credential"
        +string "/mcp/:hubId?"
        +string "/skill/:hubId?"
        +string "/knowledge/:kbId?"
        +string "/setup"
    }

    AgentView "1" *-- "1" AgentData : "contains"
    SessionRecord "n" --> "1" AgentView : "belongs_to"
    SessionRecord "1" *-- "1" SessionConfig : "configured_by"
    SessionConfig "1" *-- "1" ChatModelConfig : "uses"
    AgentData "1" *-- "1" InviteConfig : "defines_borrowing"
    RoutePaths "1" -- "1" AppLayout : "renders"
    RoutePaths "1" -- "1" SetupPageRoute : "renders"
```
Sources: [examples/web_ui/frontend/src/api/types.ts:9-14](), [examples/web_ui/frontend/src/api/types.ts:43-60](), [examples/web_ui/frontend/src/api/types.ts:116-152](), [examples/web_ui/frontend/src/App.tsx:35-66]()

---

### 8.1 前端架构与 API 客户端

前端采用模块化架构，使用 `react-router-dom` 进行导航，URL 是智能体与会话选择的唯一事实来源 [examples/web_ui/frontend/src/App.tsx:35-66]()。与后端的通信由 `types.ts` 中定义的类型化 API 模块与契约负责。事件消费通过 SSE 流管理，这些流处理 `AgentEvent` 载荷以实时更新 UI 状态。

详细信息请参阅 [前端架构与 API 客户端](#8.1)。

Sources: [examples/web_ui/frontend/src/App.tsx:35-66](), [examples/web_ui/frontend/src/api/types.ts:1-226]()

---

### 8.2 聊天组件与工具渲染器

聊天体验针对不同的内容块采用专用渲染。`ASMessageBubble` 处理智能体与用户消息，包括思考时长和音频播放。工具渲染器显示各工具特有的输出，而确认卡片和 HITL 控件则提供人机协同的交互流程 [examples/web_ui/frontend/src/components/chat/TextInput.tsx:51-100]()。

详细信息请参阅 [聊天组件与工具渲染器](#8.2)。

Sources: [examples/web_ui/frontend/src/components/chat/TextInput.tsx:51-100]()

---

### 8.3 智能体与凭据管理 UI

智能体和凭据的管理通过动态对话框与 schema 驱动的表单（`SchemaForm`）实现，这些表单消费 JSON Schema 定义，为模型参数和智能体配置渲染结构化输入。

详细信息请参阅 [智能体与凭据管理 UI](#8.3)。

Sources: [examples/web_ui/frontend/src/App.tsx:35-66]()

---

### 8.4 面板系统与工作区 UI

UI 提供了灵活的可停靠面板系统（`PanelDock`），它依据 `PanelKey` 映射动态排列列与面板 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:16-63](), [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189]()。专用面板包括用于 MCP 客户端的 `McpPanel` [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209]()、用于已装备技能的 `SkillPanel` [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:65-72]()、用于安全上下文的 `PermissionPanel` [examples/web_ui/frontend/src/components/panel/PermissionPanel.tsx:154-156]()，以及用于跟踪任务与执行依赖的 `TaskPanel` [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88]()。

详细信息请参阅 [面板系统与工作区 UI](#8.4)。

Sources: [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:16-63](), [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209](), [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:65-72](), [examples/web_ui/frontend/src/components/panel/PermissionPanel.tsx:154-156](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88]()

### 组件通信流程

下图将面向用户的面板操作与布局变更映射到底层的 React 组件，如 `PanelDock`、`McpPanel` 和 `TaskPanel`。

**停靠面板布局与交互流程**
```mermaid
sequenceDiagram
    participant User as "User(Browser)"
    participant Dock as "PanelDock"
    participant Task as "TaskPanel"
    participant Mcp as "McpPanel"
    participant HubApi as "hubApi"
    participant UseMCPHubs as "useMCPHubs"
    participant UseSkillHubs as "useSkillHubs"

    User->>Dock: "Toggle Panel (PanelKey)"
    Dock->>Dock: "Update layout Record[][] state"
    alt PanelKey is "plan"
        Dock->>Task: "Render TaskPanel (TaskContext)"
        Task-->>User: "Display tasks & completion badges"
    else PanelKey is "mcp"
        Dock->>UseMCPHubs: "Call useMCPHubs()"
        UseMCPHubs->>HubApi: "hubApi.mcp.listHubs()"
        HubApi-->>UseMCPHubs: "MCPHub[]"
        UseMCPHubs-->>Mcp: "Render McpPanel (hubs: MCPHub[])"
        Mcp-->>User: "Display MCP servers & tool lists"
    else PanelKey is "skill"
        Dock->>UseSkillHubs: "Call useSkillHubs()"
        UseSkillHubs->>HubApi: "hubApi.skill.listHubs()"
        HubApi-->>UseSkillHubs: "SkillHub[]"
        UseSkillHubs-->>SkillPanel: "Render SkillPanel (hubs: SkillHub[])"
        SkillPanel-->>User: "Display skill hubs & available skills"
    end
```
Sources: [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:197-209](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:86-88](), [examples/web_ui/frontend/src/hooks/useMCPHubs.ts:14-19](), [examples/web_ui/frontend/src/hooks/useSkillHubs.ts:14-19]()

---

---

<!-- 8.1 -->
# 8.1 前端架构与 API 客户端
## 目的与范围
本页介绍 AgentScope Web UI 的架构，这是一个使用 **React**、**Vite** 和 **TypeScript** 构建的单页应用（`[examples/web_ui/frontend/src/App.tsx:1-96]()`）。文中详述了路由引擎、API 客户端模块、TypeScript 契约类型（`[examples/web_ui/frontend/src/api/types.ts:1-225]()`）、`useMessages` 中的 Server-Sent Events（SSE）消费（`[examples/web_ui/frontend/src/hooks/useMessages.ts:110-140]()`）、国际化以及样式工具。

---

## 应用路由与组件结构

前端应用通过 `createBrowserRouter` 使用 **React Router**，以 URL 路径段驱动应用状态，并管理聊天会话、调度、通道、凭据、MCP Hub、技能 Hub 和知识库的路由（`[examples/web_ui/frontend/src/App.tsx:35-66]()`）。

应用初始化与 Provider 包装在 `App.tsx` 中配置，将路由器包裹在 `@tanstack/react-query` 的 `QueryClientProvider`、Onborda 导览 Provider 以及 `UploadProvider` 之中（`[examples/web_ui/frontend/src/App.tsx:78-93]()`）。`RouteError` 组件充当路由级错误边界，它捕获 `Outlet` 区域内的渲染故障，而不会使常驻的导航框架崩溃（`[examples/web_ui/frontend/src/components/error/RouteError.tsx]()`、`[examples/web_ui/frontend/src/App.tsx:35-46]()`）。此外，聊天页面结构依赖 `[examples/web_ui/frontend/src/pages/chat/index.tsx]()` 中的外层壳（`ChatPageInner`），它协调由 URL 推导出的参数（`agentId`、`sessionId`、`memberId`），并在侧边栏与视口挂载之间同步会话状态（`[examples/web_ui/frontend/src/pages/chat/index.tsx:92-144]()`）。

Title: "路由与组件架构"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace: Application Root & Routing"
        RootApp["App Entry Point"]
        Router["React Router Engine"]
        ErrorB["Route Error Boundary"]
    end

    subgraph "CodeEntitySpace: Implementation Files"
        App["App.tsx"]
        AppLayout["AppLayout.tsx"]
        RouteError["RouteError.tsx"]
        ChatPage["ChatPage (index.tsx)"]
        SchedulePage["SchedulePage (index.tsx)"]
        CredentialPage["CredentialPage (index.tsx)"]
        SetupPage["SetupPage (index.tsx)"]
        MCPHubPage["MCPHubPage (mcp/index.tsx)"]
        SkillHubPage["SkillHubPage (skill/index.tsx)"]
        KnowledgePage["KnowledgePage (knowledge/index.tsx)"]
        ChannelPage["ChannelPage (channel/index.tsx)"]
    end

    RootApp --> App
    App --> Router
    Router --> AppLayout
    AppLayout --> ErrorB
    ErrorB --> RouteError
    Router --> ChatPage
    Router --> SchedulePage
    Router --> CredentialPage
    Router --> SetupPage
    Router --> MCPHubPage
    Router --> SkillHubPage
    Router --> KnowledgePage
    Router --> ChannelPage
```
Sources: `[examples/web_ui/frontend/src/App.tsx:35-96]()`, `[examples/web_ui/frontend/src/pages/chat/index.tsx:92-144]`, `[examples/web_ui/frontend/src/pages/credential/index.tsx]()`

---

## API 客户端与类型系统

与 FastAPI 后端的通信通过 `src/api/` 中的模块化 API 服务封装进行，这些封装由统一的 fetch 客户端（`client.ts`）支撑，并配合 `types.ts` 中严格镜像后端 Pydantic 模型的 TypeScript 接口。

### 核心契约（`types.ts`）
`[examples/web_ui/frontend/src/api/types.ts]()` 文件定义了以契约方式将前端绑定到后端 API schema 的 TypeScript 接口。

-   **`RecordBase`**：面向类记录实体的基础接口，提供 `id`、`created_at` 和 `updated_at`（`[examples/web_ui/frontend/src/api/types.ts:3-7]()`）。
-   **`ChatModelConfig`**：指定聊天模型配置（`type`、`credential_id`、`model`、`parameters`）（`[examples/web_ui/frontend/src/api/types.ts:9-15]()`）。
-   **`TTSModelConfig`**：文本转语音模型配置参数（`[examples/web_ui/frontend/src/api/types.ts:17-22]()`）。
-   **`RealtimeModelConfig`**：实时语音模型配置（`[examples/web_ui/frontend/src/api/types.ts:24-29]()`）。
-   **`ContextConfig`**：上下文管理参数，例如 `trigger_ratio`、`reserve_ratio`、`tool_result_limit`、`compression_prompt` 和 `summary_template`（`[examples/web_ui/frontend/src/api/types.ts:31-37]()`）。
-   **`ReActConfig`**：ReAct 循环配置（`max_iters`、`stop_on_reject`）（`[examples/web_ui/frontend/src/api/types.ts:39-42]()`）。
-   **`InviteConfig`**：智能体邀请参数（`invitable`、`invite_description`）（`[examples/web_ui/frontend/src/api/types.ts:44-47]()`）。
-   **`AgentData`**：封装智能体身份、`system_prompt` 和 `chat_config`（`[examples/web_ui/frontend/src/api/types.ts:61-66]()`）。
-   **`AgentView`**：在 `RecordBase` 基础上扩展 `AgentData`、`user_id` 以及 `editable` 权限标志（`[examples/web_ui/frontend/src/api/types.ts:68-76]()`）。
-   **`SessionOrigin`**：描述会话创建来源的可辨识联合类型（`'user'`、`'schedule'`、`'channel'`、`'team'`）（`[examples/web_ui/frontend/src/api/types.ts:138-147]()`）。
-   **`SessionConfig`**：特定会话的配置，包括模型配置、工作区 ID 和 `cwd`（`[examples/web_ui/frontend/src/api/types.ts:152-172]()`）。
-   **`SessionRecord`**：持久化会话记录结构，在 `RecordBase` 基础上扩展 `user_id`、`agent_id`、`origin`、`team_id`、`config` 和 `state`（`[examples/web_ui/frontend/src/api/types.ts:177-190]()`）。

### API 客户端模块
`src/api/` 中的 API 模块封装了与后端 FastAPI 路由相对应的 HTTP 操作（`[src/agentscope/app/_router/__init__.py:1-39]()`）。

Title: "API 客户端与数据模型架构"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace: Type Definitions & Services"
        ClientBase["HTTP Client Base"]
        AgentContracts["Agent & Session Models"]
        ApiModules["Domain API Wrappers"]
        BackendRouters["Backend FastAPI Routers"]
    end

    subgraph "CodeEntitySpace: Implementation Files"
        Client["client.ts"]
        Types["types.ts"]
        AgentApi["agent.ts"]
        SessionApi["session.ts"]
        CredentialApi["credential.ts"]
        ChatApi["chat.ts"]
        WorkspaceApi["workspace.ts"]
        HubApi["hub.ts"]
        McpApi["mcp.ts"]
        SkillApi["skill.ts"]
        ScheduleApi["schedule.ts"]
        ModelApi["model.ts"]
        EmbeddingModelApi["embeddingModel.ts"]
        TtsModelApi["ttsModel.ts"]
        KnowledgeBaseApi["knowledgeBase.ts"]
        ChannelApi["channel.ts"]
        HealthApi["health.ts"]
        IndexApi["index.ts"]
        BackendAgentRouter["_agent.py"]
        BackendChatRouter["_chat.py"]
        BackendCredentialRouter["_credential.py"]
        BackendSessionRouter["_session.py"]
        BackendRouterInit["_router/__init__.py"]
    end

    ClientBase --> Client
    AgentContracts --> Types
    ApiModules --> AgentApi
    ApiModules --> SessionApi
    ApiModules --> CredentialApi
    ApiModules --> ChatApi
    ApiModules --> WorkspaceApi
    ApiModules --> HubApi
    ApiModules --> McpApi
    ApiModules --> SkillApi
    ApiModules --> ScheduleApi
    ApiModules --> ModelApi
    ApiModules --> EmbeddingModelApi
    ApiModules --> TtsModelApi
    ApiModules --> KnowledgeBaseApi
    ApiModules --> ChannelApi
    ApiModules --> HealthApi

    IndexApi --> AgentApi
    IndexApi --> SessionApi
    IndexApi --> CredentialApi
    IndexApi --> ChatApi

    AgentApi --> Client
    SessionApi --> Client
    CredentialApi --> Client
    ChatApi --> Client

    AgentApi --> Types
    SessionApi --> Types
    CredentialApi --> Types
    ChatApi --> Types

    BackendRouters --> BackendAgentRouter
    BackendRouters --> BackendChatRouter
    BackendRouters --> BackendCredentialRouter
    BackendRouters --> BackendSessionRouter
    BackendRouterInit --> BackendAgentRouter
    BackendRouterInit --> BackendChatRouter
    BackendRouterInit --> BackendCredentialRouter
    BackendRouterInit --> BackendSessionRouter
    Types --> BackendRouterInit
```
Sources: `[examples/web_ui/frontend/src/api/types.ts:3-225]()`, `[src/agentscope/app/_router/__init__.py:1-39]()`, `[src/agentscope/app/_router/_schema/__init__.py:1-213]()`

---

## 聊天交互界面与 SSE 事件消费

聊天界面通过 `useMessages` 等专用钩子和 UI 组件，协调异步消息流式传输、用户输入以及人机协同（HITL）工具执行确认（`[examples/web_ui/frontend/src/hooks/useMessages.ts:110-140]()`、`[examples/web_ui/frontend/src/components/chat/ChatContent.tsx:63-116]()`、`[examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:61-143]()`）。

-   **URL 驱动的会话状态**：通过 React Router 提取的路由参数（`agentId`、`sessionId`、`memberId`）定义活动上下文并同步会话状态（`[examples/web_ui/frontend/src/pages/chat/index.tsx:92-144]()`）。
-   **Server-Sent Events（SSE）流处理**：实时更新通过 `useMessages` 将智能体执行事件流入消息数组，跟踪回复阶段（`idle`、`streaming`、`interrupting`）并处理子智能体 HITL 的投影（`[examples/web_ui/frontend/src/hooks/useMessages.ts:73-157]()`）。
-   **工具分组与消息气泡**：`ASMessageBubble` 将连续的多个工具调用归为一组，并将它们与各自的工具结果配对（`[examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:81-143]()`）。

Sources: `[examples/web_ui/frontend/src/hooks/useMessages.ts:73-157]()`, `[examples/web_ui/frontend/src/components/chat/ChatContent.tsx:63-116]()`, `[examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:81-143]()`

---

## 国际化（i18n）

本地化通过 `react-i18next` 管理，维护相互平行的 JSON 字典。

-   **语言字典**：存放于 `[examples/web_ui/frontend/src/i18n/locales/en.json:1-55]()` 和 `[examples/web_ui/frontend/src/i18n/locales/zh.json:1-55]()`，覆盖标准操作（`common.*`）、表单定义、对话框提示与错误分类。
-   **工具摘要**：为执行次数和工具输出实现本地化规则（`[examples/web_ui/frontend/src/i18n/locales/en.json:79-95]()`、`[examples/web_ui/frontend/src/i18n/locales/zh.json:79-95]()`）。
-   **错误本地化**：将上游模型错误、速率限制、认证失败和初始化问题格式化为结构化通知（`[examples/web_ui/frontend/src/i18n/locales/en.json:125-136]()`、`[examples/web_ui/frontend/src/i18n/locales/zh.json:125-136]()`）。

Sources: `[examples/web_ui/frontend/src/i18n/locales/en.json:1-218]()`, `[examples/web_ui/frontend/src/i18n/locales/zh.json:1-274]()`

---

## 工具库与样式

通用 UI 组合依赖工具函数和共享样式辅助：
-   **查询缓存与钩子**：全局客户端配置通过 `@tanstack/react-query` 和 `useSessions` 等自定义钩子，在组件之间管理服务器状态的持久化与同步（`[examples/web_ui/frontend/src/hooks/useSessions.ts:32-112]()`）。
-   **凭据管理**：共享工具和凭据查看组件负责渲染脱敏后的密钥和模型表格（`[examples/web_ui/frontend/src/pages/credential/index.tsx:53-69]()`）。

Sources: `[examples/web_ui/frontend/src/hooks/useSessions.ts:32-112]()`, `[examples/web_ui/frontend/src/pages/credential/index.tsx:53-69]()`

---

---

<!-- 8.2 -->
# 8.2 聊天组件与工具渲染器
本页介绍 AgentScope 2.0 Web UI 中负责渲染智能体消息、输入编排流程、会话视口和工具执行详情的前端组件。该系统使用一套专用的渲染流水线，将结构化的 `Msg` 对象和 `AgentEvent` 流转换为可交互的 UI 元素。

Sources: [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:17-23](), [examples/web_ui/frontend/src/components/chat/SubagentHitlCard.tsx:23-33]()

---

## 聊天视口、聊天内容与文本输入

主聊天界面围绕核心的布局与输入组件构建：`ChatViewport`、`ChatContent`、消息滚动器以及 `TextInput`。

### ChatViewport
`ChatViewport` 是单个会话的主要容器，承载模型选择器、权限模式选择器、消息流、工作区抽屉以及团队侧边栏 [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:160-176]()。它通过 `PanelDock` 管理面板停靠 [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:29]()，并将布局配置持久化到 `localStorage` [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:92-93]()。

Sources: [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:1-176]()

### 聊天内容与消息滚动器
`ChatContent` 负责编排消息列表、输入区域（`TextInput`）、差异查看器和加载指示器 [examples/web_ui/frontend/src/components/chat/ChatContent.tsx:63-116]()。它使用滚动机制管理平滑的自动滚动，同时通过延迟阈值（`SPINNER_DELAY_MS`）避免快速加载过程中出现视觉闪烁 [examples/web_ui/frontend/src/components/chat/ChatContent.tsx:36-159]()。`message-scroller` 组件负责处理溢出与自动滚动行为 [examples/web_ui/frontend/src/components/chat/ChatContent.tsx:189-189]()。

Sources: [examples/web_ui/frontend/src/components/chat/ChatContent.tsx:1-189]()

### TextInput 组件
`TextInput` 提供动态的 textarea 输入框，支持自动增长的高度界限、文件附件处理，以及根据阶段在发送和停止操作之间切换的控制按钮 [examples/web_ui/frontend/src/components/chat/TextInput.tsx:138-184]()。它通过 `allowedInputTypes` 和 `fileProcessor` 回调支持文件附件 [examples/web_ui/frontend/src/components/chat/TextInput.tsx:73-79]()。该组件还通过 `voiceState` 和 `onVoiceToggle` 属性集成实时语音功能 [examples/web_ui/frontend/src/components/chat/TextInput.tsx:89-94]()。

Sources: [examples/web_ui/frontend/src/components/chat/TextInput.tsx:1-186]()

**聊天布局数据流**
```mermaid
graph TD
    subgraph NaturalLanguageSpace["Natural Language Space"]
        SESS["SessionRecordAndMessages"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
        VP["ChatViewport.tsx"]
        CC["ChatContent.tsx"]
        MS["message-scroller"]
        TI["TextInput.tsx"]
    end

    SESS --> VP
    VP --> CC
    CC --> MS
    CC --> TI
```
Sources: [examples/web_ui/frontend/src/pages/chat/ChatViewport.tsx:160-176](), [examples/web_ui/frontend/src/components/chat/TextInput.tsx:138-154]()

---

## 消息气泡与工具调用分组

`ASMessageBubble` 组件将 `Msg` 对象转换为一系列可视块，包括 Markdown 文本、思考块、多模态数据和工具交互。

### 工具调用分组
为保持整洁的用户体验，消息预处理依赖 `groupToolCalls`，它将连续的 `tool_call` 块折叠进单个 `tool_call_group` 容器 [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:61-80]()。

- **配对逻辑**：由于结果可能乱序或并发到达（`[call_A, call_B, result_A, result_B]`），`groupToolCalls` 在第一遍遍历中按 `id` 匹配调用与结果 [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:81-99]()。
- **孤立结果**：缺少匹配调用的结果（例如来自被中断的会话）会以独立的合成分组呈现，以防数据丢失 [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:121-140]()。

Sources: [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:61-143]()

**消息内容到气泡的映射**
```mermaid
graph TD
    subgraph NaturalLanguageSpace["Natural Language Space"]
        NL_TEXT["TextBlock"]
        NL_THINK["ThinkingBlock"]
        NL_DATA["DataBlock"]
        NL_TOOL["ToolCallBlockAndToolResultBlock"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
        MB["ASMessageBubble.tsx"]
        GTC["groupToolCalls"]
        RTC["renderToolCall"]
        AIC["AudioInlineControl"]
    end

    MB --> GTC
    GTC --> NL_TEXT
    GTC --> NL_THINK
    GTC --> NL_DATA
    GTC --> NL_TOOL

    NL_TOOL --> RTC
    NL_DATA --> AIC
```
Sources: [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:61-220]()

---

## 人机协同卡片

当工具执行需要用户批准（`PermissionDecision` 为 `ASK`）时，界面会渲染专用的确认组件。

### ConfirmCard
`ConfirmCard` 呈现待处理的工具调用，包括参数预览和交互控件 [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:17-23]()。
- **键盘导航**：支持方向键（`ArrowUp`、`ArrowDown`）和 `Enter` 来选择并确认操作 [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:49-69]()。
- **规则建议**：如果存在 `suggested_rules`，用户可以在批准调用的同时持久化一条会话级规则 [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:25-28]()。

Sources: [examples/web_ui/frontend/src/components/chat/ConfirmCard.tsx:17-74]()

### SubagentHitlCard
`SubagentHitlCard` 将团队成员（工作成员）会话发起的待处理 HITL 确认直接显示在领导者的视图中 [examples/web_ui/frontend/src/components/chat/SubagentHitlCard.tsx:8-22]()。它将一个或多个 `ConfirmCard` 实例嵌套在一个标明发起请求的工作成员智能体的标题之下 [examples/web_ui/frontend/src/components/chat/SubagentHitlCard.tsx:39-55]()。

Sources: [examples/web_ui/frontend/src/components/chat/SubagentHitlCard.tsx:8-55]()

---

## 工具渲染器与共享工具

工具渲染器通过统一的渲染结构（`_shared.tsx` 中的 `ToolCallRow`）为不同工具类型实现专用布局 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:67-111]()。

### 内置渲染器

| 渲染器 | 工具名称 | 具体行为 | 源码引用 |
| :--- | :--- | :--- | :--- |
| `BashRenderer` | `bash` | 以等宽字体渲染 shell 命令，并附带 JSON 格式的输入/输出预览。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:1-24]() |
| `ReadRenderer` | `read` | 通过构建上下文 diff，从文件内容合成统一 diff，以确保行号栏保持一致。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:1-50]() |
| `WriteRenderer`| `write` | 使用 `DiffStats` 显示 `+N -M` 差异统计，并使用 `getResultDiff` 显示文件预览。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:157-178]() |
| `EditRenderer` | `edit` | 通过 `unidiff` 或后端元数据差异计算新旧字符串之间的行变更。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:157-178]() |
| `DefaultRenderer`| *任意* | 面向 MCP 和自定义工具的兜底渲染器，显示原始输入和输出文本。 | [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:1-125]() |

Sources: [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:67-109]()

**工具渲染器分发流程**
```mermaid
graph LR
    subgraph NaturalLanguageSpace["Natural Language Space"]
        TC["ToolCallBlock"]
    end

    subgraph CodeEntitySpace["Code Entity Space"]
        RTC["renderToolCall"]
        SR["SpecificRenderer"]
        DR["DefaultRenderer"]
        TR["ToolCallRow"]
    end

    TC --> RTC
    RTC -- "If tool has specific renderer" --> SR
    RTC -- "Otherwise" --> DR
    SR --> TR
    DR --> TR
```
Sources: [examples/web_ui/frontend/src/components/chat/ASMessageBubble.tsx:27-29](), [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:67-109]()

### 共享组件与工具
- **`ToolStateIcon`**：渲染一个图标，表示工具调用的状态（`success`、`error`、`interrupted`、`denied` 或 `running`）[examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:11-24]()。
- **`getResultText`**：将 `ToolResultBlock` 的输出展平为纯文本 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:30-37]()。
- **`toolLabelClass` / `toolArgClass`**：用于统一工具标签与主要参数样式的 CSS 类 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:46-55]()。
- **`parseInput` / `tryGetFilePath` / `tryGetFileName`**：用于解析工具调用输入 JSON，并从部分 JSON 流中安全提取文件路径或文件名的工具函数 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:118-152]()。
- **`countDiffStats` / `getResultDiff`**：用于统一 diff 文本中统计插入和删除数量，以及从工具结果元数据中提取 diff 的函数 [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:157-177]()。

Sources: [examples/web_ui/frontend/src/components/chat/tool-renderers/_shared.tsx:1-184]()

---

---

<!-- 8.3 -->
# 8.3 智能体与凭据管理 UI
本页介绍 AgentScope 2.0 Web UI 中负责管理智能体、会话和凭据的界面组件与逻辑。该子系统基于 schema 驱动的架构：由 FastAPI 后端上的 Pydantic 模型生成的 JSON Schema 主导前端表单生成、字段校验与动态模型配置。

---

## Schema 驱动架构与 Schema 获取

管理 UI 通过从后端动态获取 JSON Schema 来避免硬编码表单字段 [src/agentscope/app/_router/_agent.py:91-136]()，凭据 API 端点同理 [examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:45-55]()。

- **`useAgentSchema`**：一个 React 钩子，通过 `GET /agent/schema/v2` 获取完整的 `AgentData` JSON Schema [src/agentscope/app/_router/_agent.py:91-136]()。
- **`_flatten_json_schema`**：一个在路由定义中调用的后端工具函数，它会内联 `$ref` 定义，使前端能够直接渲染所有属性，而无需解析嵌套引用 [src/agentscope/app/_router/_agent.py:126-136]()。

Sources: `src/agentscope/app/_router/_agent.py:91-136]`, `examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:45-55]()`

---

## 智能体管理 UI

智能体的创建与更新由 `AgentDialog` [examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:33-134]() 和 `EditAgentDialog` [examples/web_ui/frontend/src/components/dialog/EditAgentDialog.tsx:34-153]() 管理，二者作为 `AgentFormFields` 的包装层。

### 智能体配置数据流

```mermaid
sequenceDiagram
    participant "UI [AgentDialog]" as UI
    participant "Hook [useAgentSchema]" as Hook
    participant "API [/agent/schema/v2]" as API
    participant "Form [AgentFormFields]" as Form

    UI->>Hook: "useAgentSchema()"
    Hook->>API: "GET /agent/schema/v2"
    API-->>Hook: "AgentSchemaV2Response"
    Hook-->>UI: "schema"
    UI->>Form: "Render with schema + values"
    Note over Form: "User edits identity and chat_config"
    Form-->>UI: "onChange(section, key, value)"
    UI->>Agents: "create() / update()"
```
Sources: `examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:33-134]`, `src/agentscope/app/_router/_agent.py:91-136]()`

### AgentDialog 与 EditAgentDialog
- **`AgentDialog`**：协调智能体的初始创建。它监听 `open` 状态，使用 `defaultAgentFormValues(schema)` 初始化表单值 [examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:42-50]()，并通过钩子提交载荷。
- **`EditAgentDialog`**：处理对现有智能体实例（`AgentView`）的部分更新。它将 schema 默认值与智能体当前的配置和身份属性合并 [examples/web_ui/frontend/src/components/dialog/EditAgentDialog.tsx:42-65]()。

Sources: `examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:33-134]`, `examples/web_ui/frontend/src/components/dialog/EditAgentDialog.tsx:34-153]()`

---

## 凭据管理 UI

凭据对话框让用户通过管理钩子安全地存储和配置 API 密钥及提供方专属参数 [examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:24-35]()。

### CreateCredentialDialog 与 EditCredentialDialog
- **`CreateCredentialDialog`**：从 API 端点获取所有可用的凭据 schema [examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:45-55]()。用户通过 `Select` 选择提供方类型，并在 `SchemaForm` 中渲染匹配的字段 [examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:97-130]()。
- **`EditCredentialDialog`**：为现有凭据预填值，同时显式忽略 `writeOnly` schema 属性（例如 `api_key`），以防止密钥泄漏到纯文本表单状态中或渲染出被覆盖的空值 [examples/web_ui/frontend/src/components/dialog/EditCredentialDialog.tsx:46-58]()。

Sources: `examples/web_ui/frontend/src/components/dialog/CreateCredentialDialog.tsx:34-152]`, `examples/web_ui/frontend/src/components/dialog/EditCredentialDialog.tsx:26-118]()`

---

## 表单引擎与专用输入控件

### SchemaForm 与 ModelParametersPopover
`SchemaForm` 将 JSON Schema 类型映射为原子 UI 控件（`Switch`、`Select`、数字/文本 `Input`）[examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:107-222]()。

- **`resolveType`**：工具函数，检查 schema 属性与 `anyOf` 变体，以确定实际生效的标量类型和枚举选项 [examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:68-81]()。
- **`extractDefaults`**：直接从模型卡片 schema 中解析默认参数值 [examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:84-92]()。
- **`ModelParametersPopover`**：为 LLM、TTS 和嵌入模型的参数调优渲染详细的弹出面板 [examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:1-223]()。

### 专用选择器
- **`LlmSelect`**：按提供方类型和凭据 ID 对可用语言模型分组，支持清除选择并提示快速创建凭据 [examples/web_ui/frontend/src/components/select/LlmSelect.tsx:42-182]()。
- **`EmbeddingSelect`**：为 RAG 知识库渲染嵌入模型选项，并发出包含提供方元数据和模型卡片的 `SelectedEmbedding` 对象 [examples/web_ui/frontend/src/components/select/EmbeddingSelect.tsx:21-67]()。
- **`RealtimeModelSelect`**：为实时语音模型提供下拉选择，并带配置与参数默认值 [examples/web_ui/frontend/src/components/select/RealtimeModelSelect.tsx:29-58]()。

Sources: `examples/web_ui/frontend/src/components/popover/ModelParametersPopover.tsx:40-223]`, `examples/web_ui/frontend/src/components/select/LlmSelect.tsx:42-183]`, `examples/web_ui/frontend/src/components/select/EmbeddingSelect.tsx:21-146]`, `examples/web_ui/frontend/src/components/select/RealtimeModelSelect.tsx:29-135]()`

---

## UI 到代码实体的映射

以下图表将 Web UI 组件映射到其底层的 React 模块、钩子、API schema 和工具函数，从而在自然语言空间与代码实体空间之间建立桥梁。

**UI 组件到前端实体映射**
```mermaid
graph TD
    UIAG["AgentDialog.tsx"] --> AF["AgentFormFields.tsx"]
    AF --> SF["SchemaForm.tsx"]
    UIED["EditAgentDialog.tsx"] --> AF
    UICC["CreateCredentialDialog.tsx"] --> SF
    UIEC["EditCredentialDialog.tsx"] --> SF
    UILS["LlmSelect.tsx"] --> CL["credentialLabel()"]
    UIES["EmbeddingSelect.tsx"] --> CL
    UIPP["ModelParametersPopover.tsx"] --> TC["ChatModelConfig"]
```
Sources: `examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:1-134]`, `examples/web_ui/frontend/src/components/select/LlmSelect.tsx:1-183]`, `examples/web_ui/frontend/src/utils/common.ts:4-6]()`

**后端 Schema 到前端表单映射**
```mermaid
graph TD
    PYSchema["AgentData(BaseModel)"] --> GenSchema["_agent.py get_agent_schema_v2"]
    GenSchema --> Flatten["_flatten_json_schema"]
    Flatten --> APIWire["GET /agent/schema/v2"]
    APIWire --> Hook["useAgentSchema.ts"]
    Hook --> ReactUI["AgentDialog / AgentFormFields"]
```
Sources: `src/agentscope/app/_router/_agent.py:91-136]`, `examples/web_ui/frontend/src/components/dialog/AgentDialog.tsx:25-50]()`

### 会话重命名与通用工具
- **`RenameSessionDialog`**：提供聚焦的模态对话框，用于更新会话显示名称，支持内联校验与键盘事件处理（`Enter` 键确认）[examples/web_ui/frontend/src/components/dialog/RenameSessionDialog.tsx:24-82]()。
- **`credentialLabel`**：工具函数，返回面向用户的凭据名称，或在缺失时回退到截断的 8 字符 ID 前缀 [examples/web_ui/frontend/src/utils/common.ts:4-6]()。
- **`get_model`**：后端工厂辅助函数，根据存储的 `ChatModelConfig` 和经由 `ResourceAccessService` 解析的凭据构造 `ChatModelBase` 实例 [src/agentscope/app/_service/_model.py:11-89]()。

Sources: `examples/web_ui/frontend/src/components/dialog/RenameSessionDialog.tsx:24-82]`, `examples/web_ui/frontend/src/utils/common.ts:4-6]`, `src/agentscope/app/_service/_model.py:11-89]()`

---

---

<!-- 8.4 -->
# 8.4 面板系统与工作区 UI
AgentScope 2.0 的面板系统提供了模块化、可停靠的布局，用于监控和管理智能体及其工作区的内部状态 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:1-189]()。它通过可视化任务进度、生效中的权限，以及技能、MCP 服务器和知识库等可用资源，弥合了自主推理循环与人工监督之间的鸿沟 [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:1-163]()。

Sources: [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:1-189](), [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:1-163]()

## PanelDock 布局系统

`PanelDock` 是一个布局引擎，负责将各种信息面板排列为可水平调整大小的列网格（`ResizablePanelGroup`），每列最多包含两个可垂直调整大小的行 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:126-189]()。它使用受控的布局状态（`PanelKey[][]`）来管理可见性与位置，自身不承载内部业务逻辑 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:43-63]()。

### 数据流与架构

该系统遵循纯展示模式：停靠容器本身与领域数据无关。`PanelDescriptor` 接口定义了外层框架（标题栏、标题、图标、操作）以及预先绑定的内容节点 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:23-41]()。

| 实体 | 作用 |
| :--- | :--- |
| `PanelKey` | 可停靠类型的枚举：`'plan'`、`'mcp'`、`'skill'`、`'permission'`、`'knowledge'`、`'team'` [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:16-16]() |
| `PanelDescriptor` | 面板的元数据与内容，包括自定义标题栏操作 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:23-41]() |
| `PanelDock` | 顶层布局组件，将二维的键数组映射为可调整大小的列与行 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:143-189]() |
| `Panel` | 提供边框、标题栏和关闭按钮的可视包装层 [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:99-123]() |

Title: "PanelDock 布局结构"
```mermaid
graph TD
    subgraph "OwnerContainer"
        layout_state["layout: PanelKey[][]"]
        panels_map["panels: Record<PanelKey, PanelDescriptor>"]
    end

    OwnerContainer --> PanelDock["PanelDock"]
    
    subgraph "PanelDockComponent"
        ResizablePanelGroup_H["ResizablePanelGroup"]
        ResizablePanelGroup_H --> Col_1["ResizablePanelColumn"]
        
        subgraph "Col_1"
            ResizablePanelGroup_V["ResizablePanelGroupVertical"]
            ResizablePanelGroup_V --> Row_1["PanelChrome"]
            ResizablePanelGroup_V --> Row_2["PanelChrome"]
        end
    end

    Row_1 --> Content_Component["TaskPanel_SkillPanel_McpPanel_PermissionPanel"]
```
Sources: [examples/web_ui/frontend/src/components/panel/PanelDock.tsx:1-189]()

## 工作区管理面板

### TaskPanel（智能体进度）
`TaskPanel` 可视化智能体状态中的任务上下文，渲染任务及其当前状态（`completed`、`in_progress` 或 `pending`）和依赖关系映射 [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:11-35]()。
- **省略折叠**：超出阈值的已完成任务会通过 `filterTasksWithEllipsis` 折叠在可展开的省略标记之后 [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:46-70]()。
- **进度徽标**：在标题栏徽标中显示完成情况统计 [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:107-115]()。

Sources: [examples/web_ui/frontend/src/components/panel/TaskPanel.tsx:1-163]()

### 技能与 MCP 面板
这些面板管理当前工作区内智能体可用的工具包。

- **SkillPanel**：列出已装备的技能（`Skill[]`），通过 `useSkills` 将本地工作区技能与用户的全局库关联，以显示图标、描述和作者 [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:23-47]()。它提供文件夹上传能力与库安装对话框 [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:167-176]()。
- **McpPanel**：管理模型上下文协议（MCP）服务器（`MCPClientStatus[]`）[examples/web_ui/frontend/src/components/panel/McpPanel.tsx:37-55]()。它为已连接的服务器提供健康状态指示、工具数量和可折叠的工具详情列表，并为不健康的服务器提供错误告警横幅 [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:113-176]()。

Sources: [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:1-192](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:1-286]()

## 知识库与文档摄入流水线

知识库面板管理工作区的 RAG 配置与文档索引，并借助 `useKnowledgeDocuments` 跟踪摄入状态 [examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:16-54]()。

- **文档摄入**：`KnowledgeDocumentsPanel` 处理多阶段处理状态（`queued`、`uploading`、`pending`、`parsing`、`chunking`、`indexing`、`ready`、`error`），并根据文件大小和处理阶段动态计算进度 [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:36-150]()。
- **轮询与同步**：文档列表通过 `knowledgeBaseApi.listAllDocuments` 定期同步与刷新 [examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:38-38]()。

Title: "自然语言空间到代码实体空间：资源集成"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        UserAction["UserUploadsDocumentOrSkill"]
    end

    subgraph "CodeEntitySpace"
        SkillApi["skillApi.remove() / skillApi.list()"]
        KnowledgeApi["knowledgeBaseApi.listAllDocuments()"]
        UseSkillsHook["useSkills.ts"]
        UseDocsHook["useKnowledgeDocuments.ts"]
    end

    UserAction --> SkillApi
    UserAction --> KnowledgeApi
    SkillApi --> UseSkillsHook
    KnowledgeApi --> UseDocsHook
```
Sources: [examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:1-54](), [examples/web_ui/frontend/src/hooks/useSkills.ts:1-45](), [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:1-525]()

## 通道管理与资源安装对话框

UI 通过专用对话框和 Hub 浏览界面来辅助资源发现与安装。

### 资源发现与对话框
- **技能库集成**：`useSkills` 钩子为已安装的技能库提供数据层，支持删除与重新获取逻辑 [examples/web_ui/frontend/src/hooks/useSkills.ts:13-45]()。
- **MCP 管理**：MCP 服务器通过配置输入或库选择的方式，使用 `McpPanel` 与相关模态对话框添加 [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:13-14]()。

| 功能 | 实现 |
| :--- | :--- |
| **搜索过滤** | 对名称和描述字段进行本地字符串匹配 [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:81-84]() |
| **删除确认** | `DeleteDialog` 触发 `onRemove` 回调，将资源从工作区中清除 [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:178-189]() |
| **可折叠工具视图** | 使用 `Collapsible` 组件渲染工具签名，而不挤占面板空间 [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:131-144]() |

Title: "前端组件到后端实体映射"
```mermaid
graph LR
    subgraph "FrontendUI"
        SkillPanel_tsx["SkillPanel.tsx"]
        McpPanel_tsx["McpPanel.tsx"]
        DocPanel_tsx["KnowledgeDocumentsPanel.tsx"]
    end

    subgraph "APIHooks"
        useSkills_ts["useSkills.ts"]
        useDocs_ts["useKnowledgeDocuments.ts"]
    end

    subgraph "CodeEntitySpace"
        SkillView["SkillView"]
        MCPClientStatus["MCPClientStatus"]
        DocView["KnowledgeDocumentView"]
    end

    SkillPanel_tsx --> useSkills_ts
    useSkills_ts --> SkillView
    
    McpPanel_tsx --> McpPanelProps["McpPanelProps"]
    McpPanelProps --> MCPClientStatus

    DocPanel_tsx --> useDocs_ts
    useDocs_ts --> DocView
```
Sources: [examples/web_ui/frontend/src/components/panel/SkillPanel.tsx:1-192](), [examples/web_ui/frontend/src/components/panel/McpPanel.tsx:1-286](), [examples/web_ui/frontend/src/hooks/useSkills.ts:1-45](), [examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:1-54]()

---

---

<!-- 9 -->
# 9 高级主题
本页是面向高级用户的 AgentScope 2.0 高级功能与扩展机制的高层父级指南。主题涵盖多模态内容处理、人机协同（HITL）工作流、框架扩展点、CI/CD 流水线、长期记忆集成，以及终端/TUI 界面。

详细技术参考请参阅以下子页面：
- [多模态内容处理](#9.1) — 多模态 DataBlock（图像/音频/视频）、URLSource 与 Base64Source 的对比、媒体检索、流式 WAV 头部、提供商格式化、promote_tool_result_images。
- [人机协同（HITL）与外部执行](#9.2) — REQUIRE_USER_CONFIRM 事件、RequireExternalExecutionEvent、结果事件、CustomEvent、HintBlockEvent、中断/恢复模式，以及 ConfirmCard 流程。
- [扩展 AgentScope](#9.3) — 创建自定义工具、中间件、模型提供商、工作区后端、存储后端、Hub 提供商、通道；惰性导入与命名规则。
- [CI/CD 与开发工作流](#9.4) — GitHub Actions 工作流、pre-commit 钩子、约定式提交、issue/PR 模板、issue 分类脚本，以及 scripts/model_examples 提供商测试运行器。
- [长期记忆](#9.5) — 三种长期记忆中间件后端概览：Mem0、ReMe 和 AgenticMemory。链接到子页面。
- [终端控制台与 TUI 界面](#9.6) — launch_console()/ConsoleRenderer 与基于 Textual 的 TUI 包，以及 examples/tui 和 examples/console 演示。

---

## 9.1 多模态内容处理

AgentScope 通过嵌入在 `Msg` 中的统一内容块模型，全面支持多模态内容（图像、音频和视频）。框架自动管理内部表示（`DataBlock`）与各提供商特定 API 期望之间的格式转换。

### 内容块架构

消息使用专用块来容纳多样的内容类型，并借助 `URLSource` 和 `Base64Source` 处理媒体资源。

| 块类型 | 用途 | 源类型 | 提供商支持 |
|------------|---------|--------------|------------------|
| `TextBlock` | 纯文本内容 | 不适用 | 通用 |
| `DataBlock` | 媒体（图像、音频、视频） | `URLSource`、`Base64Source` | OpenAI、DashScope、Gemini、Anthropic |
| `ToolCallBlock`| 工具调用记录 | 不适用 | 所有提供商 |
| `ToolResultBlock`| 工具执行输出 | 不适用 | 所有提供商 |
| `ThinkingBlock` | 推理轨迹 | 不适用 | DeepSeek、DashScope、Gemini、Anthropic |

图：多模态消息处理流程
```mermaid
graph TB
    subgraph "MessageContentBlocks"
        Msg["Msg"]
        TextBlock["TextBlock"]
        DataBlock["DataBlock"]
        ToolCallBlock["ToolCallBlock"]
        ToolResultBlock["ToolResultBlock"]
        ThinkingBlock["ThinkingBlock"]
    end
    
    subgraph "SourceRepresentations"
        URLSource["URLSource"]
        Base64Source["Base64Source"]
    end
    
    subgraph "ProviderSpecificLogic"
        DashScope["DashScopeChatModel"]
        OpenAI["OpenAIChatModel"]
        Gemini["GeminiChatModel"]
        Anthropic["AnthropicChatModel"]
    end
    
    Msg --> TextBlock
    Msg --> DataBlock
    Msg --> ToolCallBlock
    Msg --> ToolResultBlock
    Msg --> ThinkingBlock
    
    DataBlock --> URLSource
    DataBlock --> Base64Source
    
    DashScope -.-> DashScopeChatModel
    OpenAI -.-> OpenAIChatModel
    Gemini -.-> GeminiChatModel
    Anthropic -.-> AnthropicChatModel
```
Sources: [src/agentscope/message/__init__.py](), [src/agentscope/message/_message.py:75-90](), [src/agentscope/tool/_response.py:96-104]()

详情请参阅[多模态内容处理](#9.1)。

---

## 9.2 人机协同（HITL）与外部执行

AgentScope 通过结构化事件类型和权限引擎，支持中断智能体的推理-行动循环，以便进行人工干预和外部授权。

### 中断与确认流程

当工具调用或操作需要确认时，`PermissionEngine` 会评估策略并返回 `ASK` 决策，发出一个 `RequireUserConfirmEvent`。结果通过 `UserConfirmResultEvent` 或 `ExternalExecutionResultEvent` 传回。

图：人机协同执行流程
```mermaid
sequenceDiagram
    participant A as "Agent"
    participant PE as "PermissionEngine"
    participant E as "AgentEvent"
    participant UI as "ConfirmCard"

    A->>PE: "check_permissions(tool_input, context)"
    PE-->>A: "PermissionDecision(behavior=PermissionBehavior.ASK)"
    A->>E: "emit(RequireUserConfirmEvent)"
    E->>UI: "Render ConfirmCard"
    UI->>E: "emit(UserConfirmResultEvent)"
    E-->>A: "Resume reasoning-acting loop"
```
Sources: [src/agentscope/agent/_agent.py:55-58](), [src/agentscope/permission/_permission.py:101-102]()

详情请参阅[人机协同（HITL）与外部执行](#9.2)。

---

## 9.3 扩展 AgentScope

AgentScope 以模块化可扩展性为设计目标。自定义组件通过标准化的基类无缝集成，同时遵循严格的惰性加载规则。

### 扩展点概览

*   **自定义工具**：实现 `ToolBase`，或通过 `FunctionTool` 包装函数。
*   **自定义中间件**：继承 `MiddlewareBase`，挂接到执行点（`on_model_call`、`on_reply`、`on_acting`）。
*   **自定义模型**：实现 `CredentialBase`、`ChatModelBase` 和 `FormatterBase`。
*   **自定义工作区**：继承 `WorkspaceBase` 以实现沙箱化执行。
*   **存储、Hub 与通道**：扩展 `StorageBase`、`MCPHubBase`、`SkillHubBase` 或 `ChannelBase`。

### 惰性导入原则
任何未在核心 `pyproject.toml` 依赖中声明的依赖，**必须**在使用处惰性导入，以保持核心包轻量。这是 AgentScope 代码审查指南中的 [MUST] 要求 [src/.gemini/styleguide.md:10-11]()。

Sources: [pyproject.toml:21-50](), [src/agentscope/tool/_base.py:30](), [src/agentscope/tool/_adapters.py:36](), [src/agentscope/middleware/_base.py:30](), [src/agentscope/workspace/_base.py:30](), [src/.gemini/styleguide.md:10-11]()

详情请参阅[扩展 AgentScope](#9.3)。

---

## 9.4 CI/CD 与开发工作流

AgentScope 依靠 GitHub Actions、pre-commit 钩子和约定式提交（Conventional Commits），在跨多操作系统的测试矩阵中保持高代码质量。

### 开发标准
*   **Python 版本**：要求 Python 3.11+ [README.md:102]()。
*   **提交校验**：PR 标题和提交必须遵循 Conventional Commits 格式（`type(scope): description`），并由自动化工作流验证 [src/.gemini/styleguide.md:93-97]()。
*   **Pre-commit 钩子**：强制执行 lint、格式化和类型检查 [src/.gemini/styleguide.md:83-87]()。

Sources: [pyproject.toml:20](), [README.md:102](), [src/.gemini/styleguide.md:83-87](), [src/.gemini/styleguide.md:93-97]()

详情请参阅[CI/CD 与开发工作流](#9.4)。

---

## 9.5 长期记忆

AgentScope 通过集成到智能体执行生命周期中的可插拔中间件后端，支持跨会话的记忆保留。这些中间件通过 `src/agentscope/middleware/__init__.py` [src/agentscope/middleware/__init__.py:7-11]() 和 `src/agentscope/middleware/_longterm_memory/__init__.py` [src/agentscope/middleware/_longterm_memory/__init__.py:4-6]() 暴露。

### 9.5.1 Mem0 中间件
`Mem0Middleware` 与 Mem0 向量后端集成，用于语义记忆检索和存储，依赖 `mem0ai>=2.0.0` [pyproject.toml:150]()。它支持自定义构建路径、搜索/添加记忆工具、提示词以及回退逻辑。

### 9.5.2 ReMeMiddleware
`ReMeMiddleware` 提供基于文件的本地记忆，通过 `on_reply` 钩子捕获对话历史并注入提示，利用定义在 `src/agentscope/middleware/_longterm_memory/_reme/__init__.py` [src/agentscope/middleware/_longterm_memory/_reme/__init__.py:1-16]() 中的嵌入式应用包。它依赖 `reme-ai>=0.4.0.6` [pyproject.toml:152]()。

### 9.5.3 AgenticMemoryMiddleware
`AgenticMemoryMiddleware` 实现由智能体驱动的 Markdown 文件记忆，通过工具和工作区持久化（`MEMORY.md`）直接管理，支持主题 frontmatter 以及智能体驱动的读写操作。

图：长期记忆架构与代码实体
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        Mem0Concept["Mem0 Vector Memory"]
        ReMeConcept["ReMe File-Based Memory"]
        AgenticConcept["Agentic Markdown Memory"]
    end

    subgraph "CodeEntitySpace"
        MiddlewareBaseClass["MiddlewareBase"]
        Mem0CodeClass["Mem0Middleware"]
        ReMeCodeClass["ReMeMiddleware"]
        AgenticCodeClass["AgenticMemoryMiddleware"]
        MemoryPackage["src/agentscope/middleware/_longterm_memory/"]
    end

    Mem0Concept --> Mem0CodeClass
    ReMeConcept --> ReMeCodeClass
    AgenticConcept --> AgenticCodeClass

    Mem0CodeClass --> MiddlewareBaseClass
    ReMeCodeClass --> MiddlewareBaseClass
    AgenticCodeClass --> MiddlewareBaseClass

    Mem0CodeClass -.-> MemoryPackage
    ReMeCodeClass -.-> MemoryPackage
    AgenticCodeClass -.-> MemoryPackage
```
Sources: [src/agentscope/middleware/__init__.py:7-11](), [src/agentscope/middleware/_base.py:30](), [src/agentscope/middleware/_longterm_memory/__init__.py:4-6](), [src/agentscope/middleware/_longterm_memory/_reme/__init__.py:1-16](), [pyproject.toml:150](), [pyproject.toml:152]()

详情请参阅[长期记忆](#9.5)。

---

## 9.6 终端控制台与 TUI 界面

为了在不启动完整 Web UI 的情况下进行交互式本地开发和调试，AgentScope 提供了控制台工具和基于 Textual 的 TUI 包。

### 界面特性
*   **`launch_console()` 与 `ConsoleRenderer`**：在标准终端中驱动流式渲染、工具确认提示和详细程度设置 [src/agentscope/console/_renderer.py:78-120]()。
*   **信号中断**：优雅处理 `Ctrl+C`（`SIGINT`），发出用户中断事件。
*   **Textual TUI 包**：TUI 功能依赖 `textual>=8.2,<9` [pyproject.toml:118-119]()，并在 `examples/tui/` 和 `examples/console/` 中演示。

图：终端与控制台代码实体架构
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        ConsoleConcept["Interactive Terminal Console"]
        TUIConcept["Textual-based TUI Application"]
    end

    subgraph "CodeEntitySpace"
        ConsoleRendererClass["ConsoleRenderer"]
        LaunchConsoleFunc["launch_console()"]
        ConsoleModule["src/agentscope/console/"]
    end

    ConsoleConcept --> LaunchConsoleFunc
    ConsoleConcept --> ConsoleRendererClass
    LaunchConsoleFunc --> ConsoleModule
    ConsoleRendererClass --> ConsoleModule
    TUIConcept -.-> ConsoleModule
```
Sources: [src/agentscope/console/_renderer.py:78-120](), [pyproject.toml:118-119]()

详情请参阅[终端控制台与 TUI 界面](#9.6)。

---

---

<!-- 9.1 -->
# 9.1 多模态内容处理
## 目的与范围

本文详细介绍 AgentScope 2.0 中的多模态内容处理。框架在 Gemini、Anthropic、Ollama、DashScope、OpenAI、Moonshot、Volcengine 和 xAI 等多种模型提供商上支持富媒体输入和输出，包括图像、音频、视频和 PDF 文档。范围涵盖基于块的消息协议（`DataBlock`、`URLSource`、`Base64Source`）、媒体检索与 base64 编码逻辑、面向全模态（omni）音频模型的流式 WAV 头部、各提供商特定的格式化实现，以及工具结果提升（`promote_tool_result_images` 与待处理媒体处理）。

Sources: [src/agentscope/message/_block.py:1-126](), [src/agentscope/formatter/_openai_formatter.py:26-198](), [src/agentscope/formatter/_dashscope_formatter.py:26-196](), [src/agentscope/formatter/_moonshot_formatter.py:24-81]()

---

## 内容块与源架构

AgentScope 通过嵌入在 `Msg` 对象中的 `DataBlock` 实例来表示消息中的多模态数据 [src/agentscope/message/_block.py:83-92]()。`DataBlock` 将实际载荷管理委托给源抽象：`URLSource` 用于 URI 或本地文件路径，`Base64Source` 用于内存中的原始编码字符串 [src/agentscope/message/_block.py:56-75]()。

### 多模态内容实体映射

下图将概念层面的多模态领域映射到代码库中具体的 Python 类和模块。

标题："多模态内容实体映射"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        UserImage["UserUploadedImage"]
        LocalFile["LocalFilePath"]
        RemoteAudio["RemoteAudioStream"]
    end

    subgraph "CodeEntitySpace"
        Msg["Msg"]
        DataBlock["DataBlock"]
        URLSource["URLSource"]
        Base64Source["Base64Source"]
    end

    UserImage -->|encoded into| Base64Source
    LocalFile -->|referenced by| URLSource
    RemoteAudio -->|referenced by| URLSource

    Msg -->|contains blocks| DataBlock
    DataBlock -->|wraps source| URLSource
    DataBlock -->|wraps source| Base64Source
```

Sources: [src/agentscope/message/_block.py:56-92]()

| 类 | 用途 | 关键属性 |
| :--- | :--- | :--- |
| `DataBlock` | 表示单条媒体（图像、音频、视频、PDF）。 | `source`、`type="data"`、`name` [src/agentscope/message/_block.py:83-94]() |
| `URLSource` | 通过 URI（Web URL 或本地路径）引用媒体。 | `url`（遵循 RFC 3986）、`media_type` [src/agentscope/message/_block.py:67-75]() |
| `Base64Source` | 在内存中包含原始媒体数据。 | `data`（base64 字符串）、`media_type` [src/agentscope/message/_block.py:56-64]() |

Sources: [src/agentscope/message/_block.py:56-94]()

---

## 媒体检索、Base64 编码与流式 WAV 头部

模型提供商经常要求媒体载荷以 base64 编码字符串或特定 data URI 格式传输。AgentScope 的格式化器层自动完成检索和转换。

### 检索逻辑与提供商编码规则
1. **本地文件**：如果 `URLSource` 指定的 URI 以 `file://` 开头，格式化器会去掉前缀，从本地文件系统读取文件字节，并将其编码为 base64 [src/agentscope/formatter/_gemini_formatter.py:86-90](), [src/agentscope/formatter/_openai_formatter.py:106-109](), [src/agentscope/formatter/_anthropic_formatter.py:190-194]()。
2. **远程 URL**：标准 `http(s)://` URL 要么直接透传（适用于 OpenAI 和 DashScope 等支持远程 HTTPS URL 的提供商）[src/agentscope/formatter/_openai_formatter.py:110-112](), [src/agentscope/formatter/_dashscope_formatter.py:132-133]()，要么通过 `requests.get()` 下载并转换为 base64 data URI（适用于 Gemini、Anthropic 和 Moonshot 等更严格的 API）[src/agentscope/formatter/_gemini_formatter.py:97-100](), [src/agentscope/formatter/_anthropic_formatter.py:196-199](), [src/agentscope/formatter/_moonshot_formatter.py:49-52]()。
3. **流式音频与 WAV 头部**：对于全模态音频模型（例如 `OpenAIChatModel` 和 `DashScopeChatModel` 中的），流式音频块会通过工具函数（`_build_streaming_wav_header`、`_build_wav_header`）处理，以即时构建有效的 WAV 头部 [src/agentscope/model/_openai_chat/_model.py:10-13](), [src/agentscope/_utils/_audio.py:1-100]()。

### 媒体检索实体映射

下图将外部媒体引用映射到内部的格式化器和请求生成代码实体。

标题："媒体检索实体映射"
```mermaid
graph TB
    subgraph "NaturalLanguageSpace"
        ExternalURL["RemoteHTTPSURL"]
        DiskFile["LocalDiskFile"]
    end

    subgraph "CodeEntitySpace"
        GeminiFormatter["_GeminiFormatterBase"]
        AnthropicFormatter["_AnthropicFormatterBase"]
        MoonshotFormatter["_moonshot_format_media_source"]
    end

    ExternalURL -->|requests.get + base64 encode| GeminiFormatter
    ExternalURL -->|requests.get + base64 encode| AnthropicFormatter
    ExternalURL -->|requests.get + base64 encode| MoonshotFormatter
    DiskFile -->|read bytes + base64 encode| GeminiFormatter
    DiskFile -->|read bytes + base64 encode| AnthropicFormatter
    DiskFile -->|read bytes + base64 encode| MoonshotFormatter
```

Sources: [src/agentscope/formatter/_gemini_formatter.py:71-108](), [src/agentscope/formatter/_anthropic_formatter.py:176-205](), [src/agentscope/formatter/_moonshot_formatter.py:27-54]()

### 媒体编码流水线

标题："模型调用中的媒体编码流程"
```mermaid
sequenceDiagram
    participant M as ChatModelBase
    participant F as FormatterBase
    participant S as _GeminiFormatterBase
    participant B as DataBlock

    M->>F: format(messages)
    loop For each message block
        F->>B: get_content_blocks()
        alt is DataBlock
            F->>S: _format_gemini_data_block(block)
            alt is Base64Source
                S-->>F: Return inline_data dict
            else is URLSource
                S->>S: Read file or requests.get(url)
                S->>S: base64.b64encode()
                S-->>F: Return inline_data dict
            end
        end
    end
    F-->>M: list[dict[str, Any]] formatted messages
```

Sources: [src/agentscope/formatter/_gemini_formatter.py:31-61]()

---

## 提供商特定的多模态格式化

不同模型后端对多模态内容需要不同的 JSON 载荷。AgentScope 将这种差异封装在各提供商特定的格式化器中。

### Gemini 格式化器（`_GeminiFormatterBase`）
- 将 `DataBlock` 格式化为 Gemini 的 `inline_data` 格式，其中包含 `data`（base64 字符串）和 `mime_type` [src/agentscope/formatter/_gemini_formatter.py:76-82]()。
- 支持 `image/*`、`audio/*`、`video/*` 和 `application/pdf` 媒体类型 [src/agentscope/formatter/_gemini_formatter.py:117-124]()。
- 通过读取本地文件处理 `file://` URL，通过下载并进行 base64 编码处理 `http(s)://` URL [src/agentscope/formatter/_gemini_formatter.py:86-100]()。

Sources: [src/agentscope/formatter/_gemini_formatter.py:31-124]()

### Anthropic 格式化器（`_AnthropicFormatterBase`）
- 将 `DataBlock` 格式化为 Anthropic 的 `image` 或 `source` 内容类型，包含 `media_type` 和 `data`（base64 字符串）[src/agentscope/formatter/_anthropic_formatter.py:176-182]()。
- 支持 `image/*`、`audio/*`、`video/*` 和 `application/pdf` 媒体类型 [src/agentscope/formatter/_anthropic_formatter.py:210-217]()。
- 下载远程 URL，并将本地文件转换为 base64 [src/agentscope/formatter/_anthropic_formatter.py:190-199]()。

Sources: [src/agentscope/formatter/_anthropic_formatter.py:158-217]()

### OpenAI 格式化器（`_OpenAIFormatterBase`）
- 将图像块映射为 `{"type": "image_url", "image_url": {"url": ...}}` [src/agentscope/formatter/_openai_formatter.py:117-120]()。
- 将音频块映射为 `{"type": "input_audio", "input_audio": {"data": ..., "format": ...}}`（支持 WAV 和 MP3）[src/agentscope/formatter/_openai_formatter.py:139-159]()。
- 将 PDF 文件映射为 OpenAI 文件内容部分 [src/agentscope/formatter/_openai_formatter.py:185-198]()。

Sources: [src/agentscope/formatter/_openai_formatter.py:30-198]()

### DashScope 格式化器（`_DashScopeFormatterBase`）
- 继承 OpenAI 兼容的多模态模式，并通过 `{"type": "video_url", "video_url": {"url": ...}}` 增加对视频数据块的显式支持 [src/agentscope/formatter/_dashscope_formatter.py:143-169]()。
- 在 `input_types` 中支持 `application/x-thinking`，以便在对话历史中回传 `reasoning_content` [src/agentscope/formatter/_dashscope_formatter.py:30-61]()。

Sources: [src/agentscope/formatter/_dashscope_formatter.py:63-169]()

### Moonshot 格式化器（`MoonshotChatFormatter`）
- 扩展 OpenAI 基础格式，但通过 `_moonshot_format_media_source()` 强制对远程图像 URL 进行本地下载和 base64 data URI 内联，因为 Moonshot 的视觉 API 拒绝原始 HTTPS URL [src/agentscope/formatter/_moonshot_formatter.py:24-56]()。
- 为思考模型（`kimi-k2.6`、`kimi-k2-thinking`）保留助手轮次中的 `reasoning_content` 字段 [src/agentscope/formatter/_moonshot_formatter.py:59-67]()。

Sources: [src/agentscope/formatter/_moonshot_formatter.py:24-81]()

### xAI 格式化器（`XAIChatFormatter`）
- 将 `DataBlock` 实例格式化为 `xai_sdk.chat.image` 对象，然后作为位置参数传给 `xai_sdk.chat.user()` [src/agentscope/formatter/_xai_formatter.py:58-97]()。
- `DataBlock` 仅支持 `image/jpeg` 和 `image/png` 媒体类型 [src/agentscope/formatter/_xai_formatter.py:113-116]()。
- 对图像内容下载远程 URL，并将本地文件转换为 base64 data URI [src/agentscope/formatter/_xai_formatter.py:76-97]()。

Sources: [src/agentscope/formatter/_xai_formatter.py:32-97](), [src/agentscope/formatter/_xai_formatter.py:113-116]()

---

## 工具结果与待处理媒体（`promote_tool_result_images`）

在多模态环境中执行的工具可能在 `ToolResultBlock` 中返回图像、图表或文件。由于许多 LLM API 强制执行严格的基于角色的内容限制（例如要求工具角色消息仅包含文本，或按特定顺序排列），格式化器实现了待处理媒体的累积与提升逻辑。

### 待处理媒体提升流程

标题："待处理媒体提升与工具结果处理"
```mermaid
graph TD
    ContentIteration["IterateMessageContentBlocks"] --> CheckBlock{BlockType}
    
    CheckBlock -->|DataBlock| AccumulateMedia["HoldMediaInPendingMediaList"]
    CheckBlock -->|ToolResultBlock| FlushPending["FlushPendingMediaIntoMessageSequence"]
    CheckBlock -->|TextBlock| AppendText["AppendTextToContentParts"]
    
    FlushPending --> OutputMessages["GenerateProviderCompatiblePayload"]
    AppendText --> OutputMessages
```

Sources: [src/agentscope/formatter/_moonshot_formatter.py:137-140](), [src/agentscope/formatter/_gemini_formatter.py:190-196](), [src/agentscope/formatter/_anthropic_formatter.py:60-72]()

- **待处理媒体缓冲区**：Moonshot、Gemini 和 Anthropic 的格式化器在块迭代期间维护一个 `pending_media` 累积器，在处理后续非工具块或工具消息之前刷新已提升的媒体元素 [src/agentscope/formatter/_moonshot_formatter.py:137-140](), [src/agentscope/formatter/_gemini_formatter.py:190-196](), [src/agentscope/formatter/_anthropic_formatter.py:60-72]()。
- **HintBlock 注入**：`HintBlock` 实例允许将多模态参考提示或用户反馈直接注入智能体推理上下文，格式化器会将其转换为适当的 `user` 角色轮次 [src/agentscope/message/_block.py:101-115](), [src/agentscope/formatter/_gemini_formatter.py:171-196](), [src/agentscope/formatter/_anthropic_formatter.py:124-157](), [src/agentscope/formatter/_moonshot_formatter.py:179-183](), [src/agentscope/formatter/_xai_formatter.py:167-181]()。

Sources: [src/agentscope/message/_block.py:101-115](), [src/agentscope/formatter/_moonshot_formatter.py:137-183](), [src/agentscope/formatter/_gemini_formatter.py:171-196](), [src/agentscope/formatter/_anthropic_formatter.py:60-157](), [src/agentscope/formatter/_xai_formatter.py:167-181]()

---

---

<!-- 9.2 -->
# 9.2 人机协同（HITL）与外部执行
本文详细介绍 AgentScope 2.0 的人机协同（HITL）与外部执行架构。内容涵盖通过 `RequireUserConfirmEvent`（`REQUIRE_USER_CONFIRM`）实现的基于权限的中断、`RequireExternalExecutionEvent` 协议、`CustomEvent` 和 `HintBlockEvent` 等带外通知事件、由 `UserInterruptEvent` 驱动的中断/恢复模式，以及 `ConfirmCard` 流程。

Sources: [src/agentscope/event/_event.py:25-67](), [tests/hitl_user_confirmation_test.py:29-103](), [tests/agent_interrupt_test.py:20-42]()

---

## 概述

AgentScope 2.0 在智能体核心推理-行动（`ReAct`）执行循环内实现了有状态的中断与恢复模式。该架构允许 `Agent` 实例 [tests/agent_basic_test.py:109]() 在遇到敏感操作或外部依赖时暂停执行，通过 `reply_stream()` 产出结构化事件流，并在收到用户授权或外部任务完成后恢复。

主要触发条件包括：
1. **权限决策（`PermissionBehavior.ASK`）**：通过 `PermissionEngine` 评估，产出一个 `RequireUserConfirmEvent` [src/agentscope/event/_event.py:59]()。
2. **外部执行（`is_external_tool = True`）**：在工具上配置 [tests/agent_basic_test.py:43]()，当执行必须在本地 Python 运行时之外进行时，产出一个 `RequireExternalExecutionEvent` [src/agentscope/event/_event.py:60]()。

Sources: [tests/agent_basic_test.py:43](), [tests/agent_basic_test.py:109](), [src/agentscope/event/_event.py:59-60]()

---

## 基于权限的确认（`REQUIRE_USER_CONFIRM`）

当智能体调用工具时，`PermissionEngine` 会对照活动的 `PermissionContext` [tests/agent_basic_test.py:18]() 检查该工具调用。如果规则返回 `PermissionBehavior.ASK`，智能体暂停执行并产出一个 `RequireUserConfirmEvent` [src/agentscope/event/_event.py:59]()。应用层以一个携带 `ConfirmResult` 响应的 `UserConfirmResultEvent` [src/agentscope/event/_event.py:62]() 作出应答，随后 ReAct 循环恢复。

### 确认数据流与代码实体映射

下图将系统概念映射到用户确认过程中涉及的具体代码实体。

标题："用户确认系统映射"

```mermaid
graph TD
    Agent["Agent._run_react_loop()"] --> PermEngine["PermissionEngine.check_permission()"]
    PermEngine -->|"Returns PermissionBehavior.ASK"| ReqEvent["RequireUserConfirmEvent"]
    ReqEvent -->|"Yields via reply_stream()"| ConfirmCard["ConfirmCard.tsx"]
    ConfirmCard -->|"Triggers User Action"| UserAction["User Click ALLOW or DENY"]
    UserAction -->|"Sends"| ResEvent["UserConfirmResultEvent"]
    ResEvent -->|"Resumes Execution"| Agent
    Agent -->|"Executes if allowed"| Tool["ToolBase.__call__()"]
```

Sources: [tests/agent_basic_test.py:18](), [src/agentscope/event/_event.py:59](), [src/agentscope/event/_event.py:62](), [tests/hitl_user_confirmation_test.py:52-56]()

---

## 外部工具执行（`REQUIRE_EXTERNAL_EXECUTION`）

配置了 `is_external_tool = True` 的工具 [tests/agent_basic_test.py:43]() 不会通过 `Toolkit.call_tool()` 在本地执行。相反，智能体发出一个 `RequireExternalExecutionEvent` [src/agentscope/event/_event.py:60]()，序列化 `ToolCallBlock` [src/agentscope/message/_base.py:16]()，并暂停，直到外部执行器产出 `ExternalExecutionResultEvent` [src/agentscope/event/_event.py:64]()。

### 外部执行时序与代码映射

标题："外部执行时序映射"

```mermaid
sequenceDiagram
    participant Agent as "Agent._run_react_loop()"
    participant Stream as "AgentEvent Stream"
    participant Executor as "External Executor"

    Agent->>Stream: "RequireExternalExecutionEvent(tool_calls)"
    Note over Agent: "Loop Paused (Waiting for Result)"
    Executor->>Executor: "Execute Tool externally via ToolBase"
    Executor->>Agent: "ExternalExecutionResultEvent(tool_call_id, result)"
    Note over Agent: "Loop Resumed"
    Agent->>Agent: "Appends ToolResultBlock and continues ReAct"
```

Sources: [tests/agent_basic_test.py:43](), [src/agentscope/event/_event.py:60](), [src/agentscope/event/_event.py:64](), [src/agentscope/message/_base.py:16]()

---

## 通知与收件箱事件（`CustomEvent` 和 `HintBlockEvent`）

AgentScope 通过专用事件类型，支持在同步模型调用循环之外进行异步事件注入：
* **`CustomEvent`**：封装自定义应用元数据、会话更新或多智能体消息传递事件 [src/agentscope/event/_event.py:66]()。
* **`HintBlockEvent`**：包装一个 `HintBlock` [src/agentscope/message/_base.py:12]()，在下一步推理之前将系统级指令、指导或收件箱提醒直接注入智能体上下文或事件流 [src/agentscope/event/_event.py:46]()。

Sources: [src/agentscope/event/_event.py:46](), [src/agentscope/event/_event.py:66](), [src/agentscope/message/_base.py:12]()

---

## 中断/恢复模式与取消

智能体执行状态在中断边界之间得以保留，以支持优雅恢复或取消：
* **`UserInterruptEvent`**：传递给已停驻或等待中的回复，以中止待处理的 HITL 工具调用，而不再执行进一步的推理-行动迭代 [src/agentscope/event/_event.py:63](), [tests/agent_interrupt_test.py:9-13]()。
* **`ReplyFinishedReason.INTERRUPTED`**：当活动任务通过 `task.cancel()` 在执行中途被取消时，智能体会将所有待处理的工具调用终结为 `INTERRUPTED` 结果状态，并以 `ReplyFinishedReason.INTERRUPTED` 终止回复流 [src/agentscope/event/_event.py:107](), [tests/agent_interrupt_test.py:5-8]()。
* **并发（`is_concurrency_safe`）**：标记为 `is_concurrency_safe = True` 的工具可在单次 ReAct 迭代中处理多个并行的外部执行或确认 [tests/agent_basic_test.py:78](), [src/agentscope/tool/_base.py:109]()。

Sources: [src/agentscope/event/_event.py:63](), [src/agentscope/event/_event.py:107](), [src/agentscope/tool/_base.py:109](), [tests/agent_basic_test.py:78](), [tests/agent_interrupt_test.py:5-13]()

---

## UI 组件与渲染器（`ConfirmCard`）

在 Web UI 配套应用中，`REQUIRE_USER_CONFIRM` 事件使用 `ConfirmCard` 组件渲染，以呈现工具参数和授权选项 [tests/hitl_user_confirmation_test.py:52-56]()。

### ConfirmCard 决策操作
`ConfirmCard` 渲染的按钮映射到三种决策行为：
1. **`ALLOW`**：允许当前执行实例继续。
2. **`DENY`**：拒绝该工具调用；智能体收到一个中断错误结果 [tests/agent_interrupt_test.py:210-225]()。
3. **`ALLOW_ALWAYS`**：在 `PermissionEngine` 中为该工具模式注册一条永久规则，允许当前及未来的调用。

### 团队 HITL 投影（`SubagentHitlCard`）
在多智能体团队中，由工作智能体发起的 HITL 请求通过 `SubagentHitlCard` 投影到团队负责人的会话上。该包装组件承载一个或多个 `ConfirmCard` 实例，并通过头部指示是哪个子智能体请求了授权。

Sources: [tests/agent_interrupt_test.py:210-225](), [tests/hitl_user_confirmation_test.py:52-56]()

---

---

<!-- 9.3 -->
# 9.3 扩展 AgentScope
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

---

<!-- 9.4 -->
# 9.4 CI/CD 与开发工作流
本文记录 AgentScope 2.0 的自动化流水线、开发环境搭建、贡献标准、负责任 AI 指南、自动化 issue 分类脚本，以及模型示例测试运行器。框架利用 `uv` 等现代工具实现高性能依赖管理，并使用 GitHub Actions 进行持续集成、自动化 issue 分类、安全门禁和包发布。

Sources: [CONTRIBUTING.md:1-15](), [.github/workflows/unittest.yml:1-15]()

---

## 1. 开发环境搭建

AgentScope 依靠 `uv` 作为主要的包和环境管理器，以确保快速、可复现的构建和严格的依赖解析 [CONTRIBUTING.md:123-130]()。

### 使用 `uv` 管理依赖
项目在 `pyproject.toml` 中定义了若干依赖组。对于本地开发，需要 `[dev]` extra，它会引入测试工具（`pytest`）、lint 工具、文档构建器，以及 `full` extra（包括 `models`、`service` 和 `storage`）[CONTRIBUTING.md:136-139]()。

**标准安装命令：**
1. 通过官方安装器安装 `uv` [CONTRIBUTING.md:123]()。
2. 创建隔离的虚拟环境：`uv venv` [CONTRIBUTING.md:124]()。
3. 激活环境：`source .venv/bin/activate` [CONTRIBUTING.md:125]()。
4. 以可编辑模式并安装开发依赖来安装 AgentScope：`uv pip install -e ".[dev]"` [CONTRIBUTING.md:127-130]()。
5. 启用 pre-commit 钩子：`pre-commit install` [CONTRIBUTING.md:132-135]()。

Sources: [CONTRIBUTING.md:118-140](), [.github/workflows/unittest.yml:17-29]()

### Pre-commit 钩子
AgentScope 通过 `pre-commit` 钩子强制执行代码质量和格式化 [CONTRIBUTING.md:132-135]()。这些检查必须在任何代码审查之前通过 [CONTRIBUTING.md:198]()。

- **强制检查**：AST 校验、YAML lint、`mypy` 严格类型检查、代码格式化和错误码验证 [.github/workflows/pre-commit.yml:33-38]()。
- **手动执行**：运行 `pre-commit run --all-files` 在本地格式化并检查所有仓库文件 [.github/workflows/pre-commit.yml:37-38]()。

Sources: [CONTRIBUTING.md:118-135](), [.github/workflows/pre-commit.yml:1-38]()

---

## 2. 贡献标准与负责任 AI 指南

对 AgentScope 的贡献必须遵守结构、风格和治理方面的约束。

### 负责任地使用 AI
AgentScope 允许贡献者使用 AI 编码助手（例如 Claude Code、Cursor、Copilot 或 Codex），前提是负责任地使用 [CONTRIBUTING.md:46-51]()。
- **人类问责**：作者是人类贡献者，而不是 AI [CONTRIBUTING.md:55]()。贡献者必须逐行检查差异，并在推送前理解每一处更改 [CONTRIBUTING.md:55-60]()。作者无法解释其代码的 PR 将被关闭 [CONTRIBUTING.md:59-60]()。
- **原子化 PR**：由 LLM 一次性生成、超过数千行的整体式 PR 无法审查，将被拒绝 [CONTRIBUTING.md:66-70]()。工作必须拆分为聚焦的、单一目的的 PR [CONTRIBUTING.md:68-70]()。
- **遵守约定**：AI 生成的代码必须遵守所有项目规则，包括模块化、可选依赖的惰性导入以及测试覆盖率 [CONTRIBUTING.md:71-75]()。

### 约定式提交与 PR 标题校验
提交消息和 PR 标题必须遵循 **Conventional Commits** 规范（`<type>(<scope>): <description>`）[CONTRIBUTING.md:128-132]()。
- **允许的类型**：`feat`、`fix`、`docs`、`ci`、`refactor`、`test`、`chore`、`perf`、`style`、`build`、`revert` [CONTRIBUTING.md:135-144]()。
- **范围规则**：范围是可选的，但必须为小写（仅允许小写字母、数字、连字符和下划线）[CONTRIBUTING.md:156-163]()。
- **Issue 与认领配额**：为维护跟踪器质量，单个贡献者同时最多只能有 5 个未关闭 issue 和 5 个活动认领 [CONTRIBUTING.md:95-98]()。

Sources: [CONTRIBUTING.md:46-188](), [.github/PULL_REQUEST_TEMPLATE.md:1-25]()

---

## 3. GitHub Actions 工作流

持续集成和仓库自动化由一组专用的 GitHub Actions 工作流驱动。

### 1. Python 单元测试覆盖率（`unittest.yml`）
在跨多操作系统的矩阵上执行 pytest 测试套件，以验证核心和工具功能 [.github/workflows/unittest.yml:1-15]()。
- **矩阵**：使用 Python 3.11 在 `ubuntu-latest`、`windows-latest` 和 `macos-26` 上运行 [.github/workflows/unittest.yml:11-12]()。
- **条件**：在 `push` 和 `pull_request` 时触发，如果 PR 标题包含 `WIP` 则跳过运行 [.github/workflows/unittest.yml:3-7]()。
- **执行**：使用 `coverage run -m pytest tests -v` 测量代码覆盖率 [.github/workflows/unittest.yml:31-35]()。
- **平台依赖**：在 Linux 运行器上，安装 `bubblewrap` 以支持沙箱化工作区后端 [.github/workflows/unittest.yml:22-26]()。

Sources: [.github/workflows/unittest.yml:1-38]()

### 2. Pre-commit（`pre-commit.yml`）
在每次 push 和 pull request 时运行 `pre-commit run --all-files`，验证仓库格式化、lint 和类型检查 [.github/workflows/pre-commit.yml:1-38]()。

Sources: [.github/workflows/pre-commit.yml:1-38]()

### 3. 自动化 Issue 分类与认领工作流（`issue-triage.yml`、`issue-claim.yml`）
- **`issue-triage.yml`**：当有新 issue 打开时触发 [.github/workflows/issue-triage.yml:10-13]()。它检查作者配额（每个用户最多 5 个未关闭 issue）[.github/workflows/issue-triage.yml:19-72]()，并在设置了 `persist-credentials: false` 的沙箱化运行器内，使用 `TRIAGE_MODEL: qwen3.8-max` 执行 `scripts/issue_triage.py`，针对 `main` 验证缺陷报告而不暴露写令牌 [.github/workflows/issue-triage.yml:18-153]()。结果写入 JSON 并映射到 GitHub 标签（`triage/confirmed`、`triage/suggest-close` 等）[.github/workflows/issue-triage.yml:154-178]()。
- **`issue-claim.yml`**：拦截贡献者请求认领 issue 的 issue 评论 [.github/workflows/issue-claim.yml:10-54]()。它调用 `scripts/claim_intent.py` 评估用户意图，并安全地分配符合条件的贡献者 [.github/workflows/issue-claim.yml:70-173]()。

Sources: [.github/workflows/issue-triage.yml:1-178](), [.github/workflows/issue-claim.yml:1-172]()

### 4. 发布与监控工作流
- **`publish-pypi.yml`**：使用 `build` 构建 Python 源码分发包和 wheel，并在 GitHub release 发布时通过 `pypa/gh-action-pypi-publish` 将其发布到 PyPI [.github/workflows/publish-pypi.yml:9-45]()。
- **`github-monitor.yml`**：将仓库事件（issue、评论、PR 更新）转发到集中式监控仓库，并通知钉钉 webhook [.github/workflows/github-monitor.yml:11-66]()。
- **`web-ui.yml`**：使用 pnpm 构建并测试 `examples/web_ui` 下的 Web UI 配套应用 [.github/workflows/web-ui.yml:1-46]()。
- **`stale.yml`**：在 60 天无活动后自动标记并关闭不活跃的 issue 和 pull request [.github/workflows/stale.yml:6-35]()。

Sources: [.github/workflows/publish-pypi.yml:1-45](), [.github/workflows/github-monitor.yml:1-66](), [.github/workflows/web-ui.yml:1-46](), [.github/workflows/stale.yml:1-35]()

---

## 4. 模型集成验证（`scripts/model_examples/`）

`scripts/model_examples/` 目录存放可执行的示例脚本，作为聊天模型提供商的功能集成测试 [scripts/model_examples/openai_chat_call.py:1-191]()。

### 提供商测试脚本
集成或更新模型提供商的开发者必须使用这些脚本验证核心能力：
- **简单文本调用**：通过 `ChatModelBase` 子类进行非流式和流式生成 [scripts/model_examples/openai_chat_call.py:27-52]()。
- **工具调用**：与 `Toolkit`、`FunctionTool` 集成，通过 `Toolkit.get_tool_schemas()` 进行模式序列化，以及多轮执行 [scripts/model_examples/openai_chat_call.py:71-134]()。
- **结构化输出**：通过 `generate_structured_output()` 使用 Pydantic `BaseModel` 模式强制输出类型化结果 [scripts/model_examples/openai_chat_call.py:140-186]()。

**关键示例运行器：**
- `openai_chat_call.py`：测试 `OpenAIChatModel` 和 `OpenAICredential` [scripts/model_examples/openai_chat_call.py:17-191]()。
- 其他提供商运行器包括 `openai_response_call.py`、`xai_call.py`、`dashscope_call.py`、`anthropic_call.py`、`gemini_call.py`、`deepseek_call.py`、`moonshot_call.py` 和 `ollama_call.py`。

Sources: [scripts/model_examples/openai_chat_call.py:1-191]()

---

## 5. 技术实现细节

### Issue 分类与认领数据流
下图说明 GitHub 事件如何调用沙箱化的 Python 脚本（`scripts/issue_triage.py` 和 `scripts/claim_intent.py`），以安全处理自然语言输入而不危及仓库写令牌。

图："Issue 分类与认领数据流"
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        E_ISSUE["issues:opened"] --> W_TRIAGE[".github/workflows/issue-triage.yml"]
        E_COMM["issue_comment:created"] --> W_CLAIM[".github/workflows/issue-claim.yml"]
    end

    subgraph "CodeEntitySpace"
        W_TRIAGE --> UV_T["uv venv setup"]
        UV_T --> SCR_T["scripts/issue_triage.py"]
        W_CLAIM --> UV_C["uv venv setup"]
        UV_C --> SCR_C["scripts/claim_intent.py"]
        SCR_T --> RES_T["/tmp/triage/result.json"]
        RES_T --> GHS_T["github.rest.issues.addLabels()"]
        RES_T --> GHS_T_COMMENT["github.rest.issues.createComment()"]
        SCR_C --> RES_C["wants_to_claim:bool"]
        RES_C --> GHS_C["github.rest.issues.addAssignees()"]
        GHS_T --> G_ISSUE["GitHub Issue"]
        GHS_T_COMMENT --> G_ISSUE
        GHS_C --> G_ISSUE
    end
```
Sources: [.github/workflows/issue-triage.yml:10-178](), [.github/workflows/issue-claim.yml:10-172](), [.github/workflows/unittest.yml:1-38]()

### 从开发到发布的流水线
下图将本地工作区开发任务和模型验证脚本与远程 GitHub Actions 持续集成及 PyPI 部署工作流关联起来。

图："从代码到部署的流程"
```mermaid
graph TD
    subgraph "LocalDevelopmentSpace"
        VENV["uv venv"] --> PIP["uv pip install -e .[dev]"]
        PIP --> PRE["pre-commit install"]
        PRE --> RUN_SCRIPTS["scripts/model_examples/openai_chat_call.py"]
    end

    subgraph "GitHubActionsCI"
        RUN_SCRIPTS -- "git push / pull_request" --> UNIT[".github/workflows/unittest.yml"]
        UNIT --> COV_RUN["coverage run -m pytest tests"]
        UNIT --> PRE_CHK[".github/workflows/pre-commit.yml"]
    end

    subgraph "ReleasePipeline"
        PRE_CHK -- "release published event" --> PUB[".github/workflows/publish-pypi.yml"]
        PUB --> BUILD["python -m build"]
        BUILD --> TEST_INSTALL["uv pip install dist/*.whl"]
        TEST_INSTALL --> PYPI["pypa/gh-action-pypi-publish"]
    end
```
Sources: [CONTRIBUTING.md:118-140](), [.github/workflows/unittest.yml:1-38](), [.github/workflows/publish-pypi.yml:1-45](), [.github/workflows/pre-commit.yml:1-38](), [scripts/model_examples/openai_chat_call.py:27-191]()

---

---

<!-- 9.5 -->
# 9.5 长期记忆
AgentScope 2.0 中的长期记忆为用户偏好、过往交互以及跨多个会话的持久事实提供持久化存储 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:1-32]()。与受模型 token 窗口限制的短期上下文不同，长期记忆使智能体能够回忆相关的历史信息，从而随时间推移保持个性化且一致的行为 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:1-32]()。

AgentScope 为长期记忆提供了三种不同的中间件实现，每种都面向不同的架构需求和存储后端。作为总体概览，本页介绍核心后端。有关细粒度的实现细节、构造参数和示例，请参阅子页面：
- [Mem0 中间件](#9.5.1) —— `Mem0Middleware`：构造路径、模式、搜索/添加记忆工具、提示词、回退逻辑、AgentScope 适配器、OSS 与托管版，以及示例。
- [ReMeMiddleware](#9.5.2) —— `ReMeMiddleware`：基于文件的记忆：参数、检索模式、延迟初始化、回写、并发、`HintBlock` 注入、会话隔离、`memory_search` 工具、示例。
- [AgenticMemoryMiddleware](#9.5.3) —— `AgenticMemoryMiddleware`：基于 Markdown 文件的记忆：记忆类型、`MEMORY.md` 索引、主题 frontmatter、由智能体驱动的读/写、工作区范围的持久化。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:1-32](), [src/agentscope/middleware/__init__.py:7-10]()

## 记忆后端比较

| 后端 | 实现类 | 存储类型 | 控制机制 | 关键特性 |
|:---|:---|:---|:---|:---|
| **Mem0** | `Mem0Middleware` | 向量数据库（Qdrant/托管版） | 混合（自动 + 工具） | 生产级、跨会话向量记忆，带提取流水线 [examples/long_term_memory/mem0/README.md:1-12]() |
| **ReMe** | `ReMeMiddleware` | 本地文件（Markdown/JSON） | 混合（自动 + 工具） | 进程内、基于文件的记忆，支持自动增量回写 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:4-18]() |
| **Agentic** | `AgenticMemoryMiddleware` | Markdown 文件 | 智能体驱动（工具） | 自管理记忆，智能体显式读写 Markdown 索引 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:1-20]() |

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:88-129](), [examples/long_term_memory/mem0/README.md:123-171](), [src/agentscope/middleware/__init__.py:7-10]()

## 架构概览

长期记忆通过定义在 `src/agentscope/middleware/_base.py` 中的 `MiddlewareBase` 抽象集成 [src/agentscope/middleware/_base.py:13-25]()。这些中间件包装智能体执行循环，拦截 `on_reply()`、`on_reasoning()` 和回复后处理等钩子，以执行检索和持久化操作。

### 图：记忆中间件逻辑流程
```mermaid
graph TD
    subgraph AgentLoop ["AgentLoopCodeSpace"]
        REPLY["Agent.reply_stream()"]
        REASON["MiddlewareBase.on_reasoning()"]
        POST["MiddlewareBase.on_reply()"]
    end

    subgraph MiddlewareBackends ["MiddlewareCodeSpace"]
        MEM0["Mem0Middleware"]
        REME["ReMeMiddleware"]
        AGENTIC["AgenticMemoryMiddleware"]
    end

    subgraph StorageSpace ["StorageSpaceEntities"]
        VDB["Vector Store / Qdrant"]
        FILES["Local Workspace Files"]
        MD["MEMORY.md / Topic Files"]
    end

    REPLY -->|"invokes retrieval"| MEM0
    REPLY -->|"invokes retrieval"| REME
    MEM0 -->|"AsyncMemory client"| VDB
    REME -->|"run_job('search')"| FILES
    REASON -->|"injects HintBlock"| REPLY
    POST -->|"auto_memory / add"| VDB
    POST -->|"auto_memory / add"| FILES
    POST -->|"auto_memory / add"| MD
```
Sources: [src/agentscope/middleware/_base.py:13-32](), [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:88-113](), [examples/long_term_memory/mem0/README.md:1-40]()

## 可用后端

### Mem0 中间件
`Mem0Middleware` 集成了 `mem0` 库，既支持通过 Qdrant 的本地 OSS 部署，也支持托管的 Mem0 Platform [examples/long_term_memory/mem0/README.md:1-12]()。它使用内部适配器将 AgentScope 聊天模型和嵌入模型桥接到 `AsyncMemory` 客户端 [examples/long_term_memory/mem0/README.md:43-94]()。该中间件提供三种构造路径，允许灵活配置模型和 `mem0_config` [examples/long_term_memory/mem0/README.md:41-94]()。它支持 `static_control`、`agent_control` 和 `both` 模式进行记忆检索与回写 [examples/long_term_memory/mem0/README.md:123-168]()。

有关详细的构造路径、模式（`static_control`、`agent_control`、`both`）和工具暴露，请参阅 [Mem0 中间件](#9.5.1)。

Sources: [examples/long_term_memory/mem0/README.md:1-42](), [src/agentscope/middleware/_longterm_memory/__init__.py:5]()

### ReMeMiddleware
`ReMeMiddleware` 在进程内嵌入 `reme-ai` 应用，利用本地文件结构实现零服务部署 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:4-18]()。它监听 `on_reply` 钩子以执行自动增量回写（`auto_memory`），同时通过 `agent.state.session_id` 动态限定会话范围 [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:14-31]()。嵌入的 ReMe 应用使用聚焦于对话记忆生命周期的最小配置，包括回写、梦境整合和搜索 [src/agentscope/middleware/_longterm_memory/_reme/_config.py:4-14]()。检索模式包括 `static_control`、`agent_control` 和 `both` [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:163-167]()。

有关参数、检索模式、后台任务协调和会话隔离，请参阅 [ReMeMiddleware](#9.5.2)。

Sources: [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:88-129](), [examples/long_term_memory/reme/README.md:1-33](), [src/agentscope/middleware/_longterm_memory/_reme/_config.py:4-14]()

### AgenticMemoryMiddleware
`AgenticMemoryMiddleware` 提供了一种透明的、基于 Markdown 的记忆架构，其中智能体是主要维护者 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:1-20]()。它依赖 `MEMORY.md` 索引文件以及工作区范围目录中的主题专属 frontmatter 文档。智能体使用显式工具读取、写入和管理其记忆，使记忆系统完全可被智能体自身观察和控制。

有关操作机制、智能体驱动的读/写工具流程以及工作区持久化，请参阅 [AgenticMemoryMiddleware](#9.5.3)。

Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:1-20](), [src/agentscope/middleware/_longterm_memory/__init__.py:4]()

## 系统实体映射

此图将架构抽象映射到代码库中的具体代码类和方法，在自然语言概念与代码实体空间之间架起桥梁。

### 图：代码实体关联
```mermaid
classDiagram
    class Agent {
        +AgentState state
        +Toolkit toolkit
        +list middlewares
        +reply_stream(Msg)
    }
    class MiddlewareBase {
        <<interface>>
        +on_reply()
        +on_reasoning()
        +on_acting()
    }
    class Mem0Middleware {
        -AsyncMemory client
        +list_tools()
        +on_reply(agent, x, y)
    }
    class ReMeMiddleware {
        -ReMe _app
        +list_tools()
        +on_reply(agent, x, y)
        +on_reasoning(agent, x, y)
    }
    class AgenticMemoryMiddleware {
        -LocalBackend backend
        +on_reasoning(agent, x, y)
    }

    Agent "1" *-- "many" MiddlewareBase : "calls hooks"
    MiddlewareBase <|-- Mem0Middleware
    MiddlewareBase <|-- ReMeMiddleware
    MiddlewareBase <|-- AgenticMemoryMiddleware
    ReMeMiddleware ..> Agent : "injects HintBlock"
    Mem0Middleware ..> Agent : "injects AssistantMsg"
```
Sources: [src/agentscope/middleware/_base.py:13-30](), [src/agentscope/middleware/_longterm_memory/_reme/_middleware.py:88-129](), [src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:1-40]()

## 安装

长期记忆后端需要可选依赖，这些依赖通过项目 extras 管理：

```bash
# For Mem0 backend
pip install "agentscope[memory-mem0]"

# For ReMe backend
pip install "agentscope[memory-reme]"
```

Sources: [examples/long_term_memory/mem0/README.md:19-30](), [examples/long_term_memory/reme/README.md:28-30]()

---

---

<!-- 9.5.1 -->
# 9.5.1 Mem0 中间件
## 目的与范围

`Mem0Middleware`（`[examples/long_term_memory/mem0/README.md:34-37]()`）利用 [mem0](https://github.com/mem0ai/mem0) 基于向量的记忆引擎，为 AgentScope 智能体提供跨会话的持久记忆（`[examples/long_term_memory/mem0/README.md:3-5]()`）。它在推理之前检索相关的历史事实，并在跨独立会话的行动之后持久化新的洞察（`[examples/long_term_memory/mem0/README.md:5-8]()`）。

Sources: `[examples/long_term_memory/mem0/README.md:3-37]()`

---

## 架构与数据流

该中间件通过 `on_reply` 钩子集成到智能体执行生命周期中，同时支持开源（`mem0.AsyncMemory`）和托管（`mem0.AsyncMemoryClient`）后端（`[examples/long_term_memory/mem0/README.md:10-17]`、`[examples/long_term_memory/mem0/README.md:74-76]()`）。

### 图：记忆生命周期与执行流程
以下时序图展示了在 `both` 模式的单轮对话期间，`Agent`、`Mem0Middleware`（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:86-88]()`）与 `mem0` 后端之间的交互，并将执行步骤映射到代码实体。

```mermaid
sequenceDiagram
    participant U as "User"
    participant A as "Agent"
    participant M as "Mem0Middleware"
    participant B as "AsyncMemory"
    
    U->>A: "UserMsg"
    A->>M: "on_reply (pre-hook)"
    M->>B: "search(query=UserMsg)"
    B-->>M: "[Fact 1, Fact 2]"
    M-->>A: "Continue"
    
    A->>A: "Ingest UserMsg"
    A->>M: "Emit ReplyStartEvent"
    M->>A: "state.context.append(HintBlock)"
    
    A->>A: "Reasoning (LLM)"
    opt Agent-Controlled Search
        A->>M: "_SearchMemoryTool (search_memory)"
        M->>B: "search(kw)"
        B-->>M: "[Fact 3]"
        M-->>A: "ToolResultBlock"
    end
    
    A->>A: "Acting / Reply Generation"
    A-->>U: "AssistantMsg"
    
    A->>M: "on_reply (post-hook)"
    M->>B: "add([UserMsg, AssistantMsg])"
    B-->>M: "Done"
```
Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:86-88]`, `[examples/long_term_memory/mem0/oss_demo.py:93-152]()`

---

## 构造路径与配置

该中间件提供三种不同的构造路径（`[examples/long_term_memory/mem0/README.md:41-94]()`）：

| 路径 | 必需参数 | 行为 |
| :--- | :--- | :--- |
| **模型** | `chat_model`、`embedding_model` | 使用 AgentScope 模型构建本地 OSS `AsyncMemory`（`[examples/long_term_memory/mem0/README.md:44-51]()`）。 |
| **模型 + 配置** | `chat_model`、`embedding_model`、`mem0_config` | 用 AgentScope 适配器覆盖 `mem0_config` 中的 `.llm` 和 `.embedder`，同时保留其他设置（`[examples/long_term_memory/mem0/README.md:60-72]()`）。 |
| **客户端** | `client` | 接受预构建的 `AsyncMemory` 或 `AsyncMemoryClient`，其优先级绝对高于模型参数（`[examples/long_term_memory/mem0/README.md:74-94]()`）。 |

Sources: `[examples/long_term_memory/mem0/README.md:41-110]()`

---

## 运行模式

`mode` 参数用于配置检索行为（`[examples/long_term_memory/mem0/README.md:122-125]()`）：

1. **`static_control`**：在轮次开始前自动查询 mem0，并将检索到的事实注入 `state.context`，在轮次结束后回写对话（`[examples/long_term_memory/mem0/README.md:127-145]()`）。
2. **`agent_control`**：暴露 `search_memory` 和 `add_memory` 工具，不进行自动上下文注入或回写（`[examples/long_term_memory/mem0/README.md:147-164]()`）。
3. **`both`（默认）**：将自动检索/回写与智能体可调用的记忆工具相结合（`[examples/long_term_memory/mem0/README.md:166-168]()`）。

Sources: `[examples/long_term_memory/mem0/README.md:122-168]()`

---

## AgentScope 适配器架构

适配器层将同步的 `mem0` 接口转换为异步的 AgentScope 模型（`[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:2-16]()`）。

### 图：自然语言空间到代码实体空间（适配器模式）

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        LS1["mem0MemoryExtraction"]
        LS2["mem0EmbeddingGeneration"]
    end

    subgraph "CodeEntitySpace"
        L_BASE["LLMBase"]
        E_BASE["EmbeddingBase"]
        AS_LLM["AgentScopeLLM"]
        AS_EMB["AgentScopeEmbedding"]
        BRIDGE["_AsyncBridge"]
        CM_BASE["ChatModelBase"]
        EM_BASE["EmbeddingModelBase"]
    end

    LS1 --> L_BASE
    LS2 --> E_BASE
    L_BASE --> AS_LLM
    E_BASE --> AS_EMB
    AS_LLM --> BRIDGE
    AS_EMB --> BRIDGE
    BRIDGE -.->|"run_coroutine_threadsafe"| CM_BASE
    BRIDGE -.->|"run_coroutine_threadsafe"| EM_BASE
```
Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:63-120]`, `[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:255-274]()`

- **`_AsyncBridge`**：在守护线程上维护专用事件循环，以便从同步的 mem0 调用中执行异步 AgentScope 协程（`[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:63-88]()`）。
- **`AgentScopeLLM`**：通过 `ChatModelBase` 路由生成请求，实现 `mem0.llms.base.LLMBase`（`[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:94-120]()`）。
- **`AgentScopeEmbedding`**：通过 `EmbeddingModelBase` 实现 `mem0.embeddings.base.EmbeddingBase`（`[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:255-274]()`）。

Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_agentscope_adapter.py:1-274]()`

---

## 记忆工具与回退逻辑

在 `agent_control` 或 `both` 模式下运行时，该中间件会注册专用工具（`[src/agentscope/middleware/_longterm_memory/_mem0/_tools.py:3-10]()`）：

- **`_SearchMemoryTool`（`search_memory`）**：通过 `asyncio.gather` 执行并行关键词搜索，并对结果去重（`[src/agentscope/middleware/_longterm_memory/_mem0/_tools.py:61-149]()`）。
- **`_AddMemoryTool`（`add_memory`）**：持久化结构化事实，并带有回退提取机制，以保障存储可靠性（`[src/agentscope/middleware/_longterm_memory/_mem0/_tools.py:151-225]`、`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:441-477]()`）。

Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_tools.py:61-225]`, `[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:441-477]()`

---

## 上下文注入与提示词

- **系统提示词**：追加 `DEFAULT_TOOL_INSTRUCTIONS`，以指导模型使用记忆工具（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:77-83]()`）。
- **上下文提示**：在收到 `ReplyStartEvent` 时，追加一条包含 `HintBlock` 的 `AssistantMsg`（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:346-383]()`）。

常量：
- `DEFAULT_MEMORY_SECTION_HEADER`：`"## Relevant memories from past conversations"`（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:71]()`）。
- `DEFAULT_MEMORY_SECTION_INTRO`：相关性指令字符串（`[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:72-75]()`）。

Sources: `[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:71-83]`, `[src/agentscope/middleware/_longterm_memory/_mem0/_middleware.py:346-383]()`

---

## 示例用法（`oss_demo.py`）

可运行脚本 `examples/long_term_memory/mem0/oss_demo.py` 演示了使用开源后端为 `user_id="alice"` 提供跨会话记忆持久化（`[examples/long_term_memory/mem0/oss_demo.py:2-27]()`）。它在执行前清理本地状态，并从 `agent.reply_stream` 流式输出响应（`[examples/long_term_memory/mem0/oss_demo.py:120-174]()`）。

Sources: `[examples/long_term_memory/mem0/oss_demo.py:2-174]()`

---

---

<!-- 9.5.2 -->
# 9.5.2 ReMeMiddleware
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

---

<!-- 9.5.3 -->
# 9.5.3 AgenticMemoryMiddleware
`AgenticMemoryMiddleware` 提供了一种基于 Markdown 文件的长期记忆系统，持久记录直接存储在智能体的工作区内。与基于向量数据库的记忆中间件不同，该架构依赖智能体本身通过文件系统工具（`Read`、`Write`）执行读写操作，从而确保完全透明、可供人工编辑，并且无需外部向量嵌入依赖即可运行 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:4-15]()。

---

## 1. 概览与数据流

该中间件在智能体工作区内维护一个专用目录存储。它将高层索引文件 `MEMORY.md` 注入系统提示词，使智能体能够动态检查、查询和更新长期事实 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:4-7]()。

### 核心组件
*   **`MEMORY.md`**：索引文件，包含指向各个主题文件的 Markdown 链接和摘要，通过 `on_system_prompt` 注入系统提示词 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-47]()。
*   **主题文件**：包含持久记录（例如用户画像、项目上下文）的 Markdown 文件，其前缀是由 `_MemoryFileHeader` 解析的 YAML frontmatter [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:28-43]()。
*   **智能体驱动的管理**：智能体使用标准文件系统工具管理自己的记忆库 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-57]()。

### 图：智能体记忆数据流（从自然语言到代码实体）
```mermaid
sequenceDiagram
    participant AgentNode as "Agent (agentscope.agent.Agent)"
    participant MiddlewareNode as "AgenticMemoryMiddleware (src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py)"
    participant ToolkitNode as "Toolkit (agentscope.tool.Toolkit)"
    participant WorkspaceNode as "WorkspaceBase (agentscope.workspace.WorkspaceBase)"

    Note over AgentNode, WorkspaceNode: "Initialization & Prompt Injection Phase"
    AgentNode->>MiddlewareNode: "on_system_prompt(ctx)"
    MiddlewareNode->>WorkspaceNode: "read_file('Memory/MEMORY.md')"
    WorkspaceNode-->>MiddlewareNode: "Markdown Index Content"
    MiddlewareNode-->>AgentNode: "Append SystemMsg Index"

    Note over AgentNode, WorkspaceNode: "Agent-Driven Read/Write Execution"
    AgentNode->>ToolkitNode: "call_tool('Write', filename='Memory/user.md')"
    ToolkitNode->>WorkspaceNode: "backend.write_file()"
    AgentNode->>ToolkitNode: "call_tool('Write', filename='Memory/MEMORY.md')"
    ToolkitNode->>WorkspaceNode: "backend.write_file()"
```
Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:4-15](), [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-57]()

---

## 2. 记忆类型与 Schema

长期记忆条目被划分为离散的功能类型，以指导智能体进行组织 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:59-148]()。

| 记忆类型 | 描述 | 保存时机 |
| :--- | :--- | :--- |
| `user` | 用户角色、目标、职责和知识水平 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:65-85]()。 | 当发现用户偏好或专业能力时 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:78-80]()。 |
| `feedback` | 关于方法的指导——应避免什么、应重复什么 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:98-120]()。 | 当用户纠正你的方法，或确认某种非显而易见的做法有效时 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:106-112]()。 |
| `project` | 关于正在进行的工作、任务、缺陷或计划的上下文 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:140-148]()。 | 当了解到谁在做什么、为什么做或截止时间时 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:145-148]()。 |

Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:59-148]()

### 主题文件 Frontmatter Schema
主题文件遵循由 `_MemoryFileHeader` 管理的结构化 YAML frontmatter 格式 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:28-43]()：

```markdown
---
name: <Short Title>
description: <One-line summary for retrieval evaluation>
type: <user | feedback | project | reference>
---

<Memory body content>
```
Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:28-43](), [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:59-64]()

---

## 3. 实现细节

`AgenticMemoryMiddleware` 继承自 `MiddlewareBase`，并挂接到智能体生命周期方法（`on_system_prompt` 和 `on_reasoning`）[src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:17-42]()。

### 图：代码实体架构（从自然语言到代码实体）
```mermaid
classDiagram
    class AgenticMemoryMiddleware {
        +str memory_dir
        +on_system_prompt(ctx)
        +on_reasoning(ctx)
        -_get_memory_index()
    }
    class MiddlewareBase {
        <<abstract>>
        +on_system_prompt()
        +on_reply()
        +on_reasoning()
    }
    class AgentNode["Agent"] {
        +AgentState state
        +Toolkit toolkit
        +list middlewares
    }
    class _MemoryFileHeader {
        +str filename
        +str path
        +str description
        +str type
    }
    class WorkspaceBase {
        +write_file()
        +read_file()
    }
    AgenticMemoryMiddleware --|> MiddlewareBase : "inherits"
    AgentNode "1" *-- "n" AgenticMemoryMiddleware : "executes"
    AgenticMemoryMiddleware ..> _MemoryFileHeader : "parses"
    AgenticMemoryMiddleware ..> WorkspaceBase : "uses for FS access"
```
Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:17-42](), [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:28-41]()

### 核心函数
1.  **系统提示词注入**：通过 `WorkspaceBase` 读取 `MEMORY.md`，并将其追加到系统指令中 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-47]()。`DEFAULT_MEMORY_INSTRUCTIONS` 常量提供初始提示词模板，其中包含有关记忆类型及其使用方式的详细信息 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-148]()。
2.  **相关性选择**：在 `on_reasoning` 期间，中间件可以评估活跃主题的头部，并将相关片段作为 `HintBlock` 消息注入智能体上下文。此过程涉及对 LLM 的结构化输出调用，以根据当前对话选择相关的记忆文件 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:20-20]()。`_MemorySelection` Pydantic 模型定义了此选择所期望的结构化输出 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:200-203]()。
3.  **工作区持久化**：所有记忆文件都存储在智能体 `WorkspaceBase` 实例内的专用 `memory_dir` 下，确保跨会话的持久性。该目录通常默认命名为 `Memory` [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-48]()。`WorkspaceBase` 抽象负责底层文件系统操作，无论它是 `LocalWorkspace`、`DockerWorkspace`、`E2BWorkspace`、`OpenSandboxWorkspace`、`K8sWorkspace` 还是 `DaytonaWorkspace` [src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py:123-124](), [src/agentscope/workspace/_k8s/_k8s_workspace.py:142-143](), [src/agentscope/workspace/_daytona/_daytona_workspace.py:146-147]()。

Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:17-57](), [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:200-203](), [src/agentscope/workspace/_opensandbox/_opensandbox_workspace.py:123-124](), [src/agentscope/workspace/_k8s/_k8s_workspace.py:142-143](), [src/agentscope/workspace/_daytona/_daytona_workspace.py:146-147]()

---

## 4. 示例用法

要使用 `AgenticMemoryMiddleware`，请为智能体配置标准文件工具（`Read` 和 `Write`）以及该中间件实例 [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:44-57]()。

```python
from agentscope.middleware import AgenticMemoryMiddleware
from agentscope.agent import Agent
from agentscope.tool import Toolkit

# Initialize memory middleware
memory_mw = AgenticMemoryMiddleware()

# Bind middleware and tools to the agent
agent = Agent(
    name="memory_assistant",
    model=model,
    toolkit=Toolkit(tools=["Read", "Write"]),
    middlewares=[memory_mw]
)
```
Sources: [src/agentscope/middleware/_longterm_memory/_agentic_memory/_middleware.py:17-57]()

---

---

<!-- 9.6 -->
# 9.6 终端控制台与 TUI 界面
本页介绍 AgentScope 2.0 中的终端界面选项：基于行的终端控制台（`launch_console()` 和 `ConsoleRenderer`），以及基于 Textual 的丰富交互式文本用户界面（TUI）包（`src/agentscope/tui`）[src/agentscope/console/__init__.py:1-20](), [src/agentscope/tui/__init__.py:1-20]()。本页详细介绍它们的架构、流式事件模型、人机协同（HITL）确认流程、键盘驱动表单以及配套的演示应用（`examples/console` 和 `examples/tui`）[src/agentscope/console/_console.py:99-169](), [examples/tui/README.md:1-28]()。

Sources: [src/agentscope/console/__init__.py:1-20](), [src/agentscope/console/_console.py:99-169](), [src/agentscope/tui/__init__.py:1-20](), [src/agentscope/tui/_launcher.py:44-154]()

---

## 终端控制台界面

终端控制台界面提供了一个轻量级、基于行的环境，用于直接从终端与智能体交互。它专为智能体的快速原型设计、调试和测试而设计，无需完整 Web 服务或自定义 UI 开发的开销。

### 概览

控制台系统围绕 `agentscope.console` 包中定义的两个主要类展开：
1.  **`ConsoleRenderer`**：位于 `src/agentscope/console/_renderer.py` 的被动渲染器，使用 `rich` 库将 `AgentEvent` 流转换为人类可读的终端输出 [src/agentscope/console/_renderer.py:1-100]()。
2.  **`launch_console()`**：定义在 `src/agentscope/console/_console.py` 中的交互式聊天循环，负责管理用户输入、工具调用确认和中断处理 [src/agentscope/console/_console.py:99-169]()。

Sources: [src/agentscope/console/_console.py:99-169](), [src/agentscope/console/_renderer.py:1-100]()

---

### ConsoleRenderer 实现

`ConsoleRenderer` 充当 `Agent.reply_stream()` 方法的消费者。它按顺序处理事件，并处理流式工具调用的缓冲，以确保输出保持整洁易读 [src/agentscope/console/_renderer.py:78-158]()。

#### 详细级别
渲染器支持三个详细级别（定义为 `Verbosity = Literal["quiet", "default", "debug"]`），用于控制显示信息的详细程度 [src/agentscope/console/_renderer.py:40-42]()：

| 级别 | 描述 |
| :--- | :--- |
| `quiet` | 仅显示最终流式回复文本和错误 [src/agentscope/console/_renderer.py:133-133]()。 |
| `default` | 此外还显示思考、工具调用/结果、提示块、token 用量和人机协同通知 [src/agentscope/console/_renderer.py:134-135]()。 |
| `debug` | 此外还显示生命周期事件以及默认不可见的其他事件 [src/agentscope/console/_renderer.py:136-137]()。 |

#### 关键渲染逻辑
*   **流式增量**：`TextBlockDeltaEvent` 和 `ThinkingBlockDeltaEvent` 在到达时立即打印，以提供实时反馈 [src/agentscope/console/_renderer.py:163-170]()。
*   **缓冲的工具调用**：为防止并行执行期间交错输出，工具调用参数和结果会被缓冲，并仅在收到各自的 `EndEvent` 时作为完整块打印 [src/agentscope/console/_renderer.py:93-97]()。
*   **截断**：工具结果可以截断为特定行数（通过 `max_tool_result_lines`），以防止过长日志弄乱终端 [src/agentscope/console/_console.py:108-144]()。

Sources: [src/agentscope/console/_renderer.py:1-200](), [src/agentscope/console/_console.py:108-144]()

---

### 交互式控制台循环（`launch_console`）

`launch_console()` 函数为单个智能体或满足 `PipelineProtocol` 的流水线实现完整的 REPL（读取-求值-打印循环）[src/agentscope/console/_console.py:105-169]()。

#### 数据流与代码实体映射

标题：控制台交互与事件循环架构
```mermaid
graph TD
    UserTerminalInput["UserTerminalInput"] -- "Input Text" --> InputThread["asyncio_to_thread_input"]
    InputThread -- "UserMsg" --> AgentReply["Agent.reply_stream"]
    
    subgraph "ConsoleExecutionLoop_agentscope.console._console"
        AgentReply -- "AgentEvent Stream" --> Renderer["ConsoleRenderer.render"]
        Renderer -- "Rich Text" --> StdoutTerminal["StdoutTerminal"]
    end

    subgraph "HumanInTheLoop_agentscope.console._console"
        AgentReply -- "RequireUserConfirmEvent" --> ConfirmPrompt["_confirm"]
        ConfirmPrompt -- "y/n/a choice" --> UserConfirmResult["UserConfirmResultEvent"]
        UserConfirmResult -- "Resumption" --> AgentReply
    end

    subgraph "InterruptionHandling"
        SIGINT["Ctrl+C SIGINT"] --> TaskCancel["task.cancel"]
        TaskCancel --> InterruptEvent["UserInterruptEvent"]
    end
```
Sources: [src/agentscope/console/_console.py:18-97](), [src/agentscope/console/_console.py:99-169]()

#### 工具调用确认流程
当智能体尝试执行需要权限的工具时（触发 `RequireUserConfirmEvent`），控制台会通过 `_confirm()` 进入确认子循环 [src/agentscope/console/_console.py:74-102]()：
1.  **y（是）**：允许该特定工具调用一次 [src/agentscope/console/_console.py:83-98]()。
2.  **n（否）**：拒绝该工具调用 [src/agentscope/console/_console.py:83-98]()。
3.  **a（始终）**：接受该工具调用，并自动将 `suggested_rules` 注册到智能体的 `PermissionEngine` 中 [src/agentscope/console/_console.py:78-98]()。

#### 中断处理
控制台使用 `loop.add_signal_handler` 挂接 `signal.SIGINT`（Ctrl+C）[src/agentscope/console/_console.py:51-54]()。在回复期间触发时：
*   当前 `reply_stream` 任务通过 `task.cancel()` 取消 [src/agentscope/console/_console.py:50-53]()。
*   只要 `react_config.interruption_raise_cancelled_error` 为 false，智能体就会处理取消 [src/agentscope/console/_console.py:25-28]()。
*   如果在确认提示期间被中断，则会生成 `UserInterruptEvent` 以中止挂起的回复 [src/agentscope/console/_console.py:163-175]()。

Sources: [src/agentscope/console/_console.py:18-102](), [src/agentscope/console/_console.py:105-175](), [tests/console_test.py:40-88]()

---

## 基于 Textual 的 TUI 包（`src/agentscope/tui`）

AgentScope 在 `textual` 库之上提供了一个高级的全屏文本用户界面 [src/agentscope/tui/__init__.py:1-20]()。它支持实时 Markdown 渲染、可折叠的思考部分、交互式工具调用确认，以及用于外部执行（`AskUser`）的键盘优先表单引擎 [examples/tui/README.md:1-28]()。

### 架构与模块布局

TUI 包（`src/agentscope/tui`）被分解为多个模块化内部文件：
*   **`__init__.py`**：公开公共控件（`ChatUI`、`MessagesUI`）和启动器（`launch_tui`、`launch_realtime_ui`），并在缺少 `textual` 时抛出带有明确提示的 ImportError [src/agentscope/tui/__init__.py:1-20]()。
*   **`_launcher.py`**：实现独立应用（`_AgentScopeTUI`、`_RealtimeTUI`）以及 `launch_tui()` 等启动器，管理串行化的回复流式传输和事件消费者 [src/agentscope/tui/_launcher.py:44-189]()。
*   **`_chat.py`**：定义可组合的聊天组件，包括 `ChatUI`、`ComposerUI` 和 `HitlUI`（用于待处理工具交互的模态控件）[src/agentscope/tui/_chat.py:1-190]()。
*   **`_messages.py`**：提供只读历史容器 `MessagesUI` 以及块控件，这些控件能高效消费增量更新，而不会重新排序或重建未更改的块 [src/agentscope/tui/_messages.py:1-100]()。
*   **`_ask_user.py`**：实现 `AskUserUI`，这是一个键盘驱动的表单控件，用于渲染 `AskUser` 工具调用，支持单选、多选和 `Other` 文本输入 [src/agentscope/tui/_ask_user.py:45-132]()。

Sources: [src/agentscope/tui/__init__.py:1-20](), [src/agentscope/tui/_launcher.py:44-189](), [src/agentscope/tui/_chat.py:1-190](), [src/agentscope/tui/_ask_user.py:45-132]()

---

### 数据流与 TUI 执行模型

标题：TUI 事件处理与组件架构
```mermaid
graph TD
    UserTUIKeypress["UserTUIKeypress"] -- "ChatUI.Submitted" --> Launcher["launch_tui / _AgentScopeTUI"]
    Launcher -- "Agent.reply_stream" --> AgentEventStream["AgentEventStream"]
    
    subgraph "TUIEventProcessing_agentscope.tui._messages"
        AgentEventStream -- "Append Event" --> TargetMsg["Msg.append_event"]
        TargetMsg -- "update_message" --> MessagesUI["MessagesUI"]
        MessagesUI -- "Targeted Diff" --> BlockUIs["TextBlockUI / ThinkingUI / ToolGroupUI"]
    end

    subgraph "HumanInTheLoop_AskUser_agentscope.tui"
        AgentEventStream -- "RequireUserConfirmEvent" --> HitlUI["HitlUI"]
        HitlUI -- "UserConfirmResultEvent" --> Launcher
        AgentEventStream -- "AskUser tool call" --> AskUserUI["AskUserUI"]
        AskUserUI -- "ExternalExecutionResultEvent" --> Launcher
        Launcher -- "Resume reply_stream" --> AgentReply["Agent.reply_stream"]
    end

    subgraph "RealtimeTUI_agentscope.tui._launcher"
        RealtimeAgent["RealtimeAgent"] -- "Audio Stream" --> RealtimeTUI["_RealtimeTUI"]
        RealtimeTUI -- "Transcripts" --> MessagesUI
        Transport["TransportBase"] -- "Audio Input" --> RealtimeTUI
    end
```
Sources: [src/agentscope/tui/_launcher.py:44-189](), [tests/tui_test.py:74-90](), [examples/tui/README.md:1-161](), [src/agentscope/tui/_messages.py:1-100](), [src/agentscope/tui/_ask_user.py:45-132]()

#### 关键 TUI 组件与交互

*   **`ChatUI`**：`src/agentscope/tui/_chat.py` 中的主复合控件，结合用于显示历史的 `MessagesUI` 和用于用户输入的 `ComposerUI` [src/agentscope/tui/_chat.py:1-190]()。它会发出 `Submitted`、`Confirmed`、`ExternalExecutionSubmitted` 和 `InterruptRequested` 事件 [examples/tui/README.md:95-112]()。
*   **`MessagesUI`**：在 `src/agentscope/tui/_messages.py` 中负责渲染 `Msg` 对象列表。它通过比较消息 ID 和块 ID 来高效更新单个消息及其内容块，避免完全重新渲染 [src/agentscope/tui/_messages.py:1-100](), [tests/tui_test.py:111-144]()。
    *   **`TextBlockUI`**：渲染 `TextBlock` 内容，支持流式增量更新而无需重建控件 [src/agentscope/tui/_messages.py:107-140]()。
    *   **`ThinkingUI`**：在可折叠控件中显示 `ThinkingBlock` 内容，并显示已用时间 [src/agentscope/tui/_messages.py:145-183]()。
    *   **`ToolGroupUI`**：管理消息内 `ToolCallBlock` 和 `ToolResultBlock` 的显示，即使结果乱序到达也能确保正确排序 [src/agentscope/tui/_messages.py:68-69](), [tests/tui_test.py:177-201]()。
*   **`_AgentScopeTUI`**：`launch_tui()` 在 `src/agentscope/tui/_launcher.py` 中使用的应用类。它串行化对 `Agent.reply_stream()` 的调用，以防止对智能体上下文的并发修改 [src/agentscope/tui/_launcher.py:155-176]()。它还负责将 `AgentEvent` 流折叠为用于显示的 `Msg` 对象 [src/agentscope/tui/_launcher.py:93-135]()。
*   **`_RealtimeTUI`**：用于 `RealtimeAgent` 交互的专用启动器，处理连续音频流并显示转录文本 [src/agentscope/tui/_launcher.py:345-355]()。
*   **人机协同（HITL）**：当收到 `RequireUserConfirmEvent` 时，`HitlUI` 会替换输入组件，允许用户通过键盘导航批准或拒绝工具调用 [examples/tui/README.md:20-21]()。
*   **`AskUser` 工具**：`src/agentscope/tui/_ask_user.py` 中的 `AskUserUI` 控件为 `AskUser` 工具调用提供键盘驱动的表单，支持单选、多选和自由文本输入，并返回符合 Schema 的结构化元数据 [src/agentscope/tui/_ask_user.py:45-132](), [examples/tui/README.md:24-26]()。

Sources: [src/agentscope/tui/_launcher.py:44-189](), [src/agentscope/tui/_chat.py:1-190](), [src/agentscope/tui/_messages.py:1-100](), [src/agentscope/tui/_ask_user.py:45-132](), [tests/tui_test.py:111-144](), [tests/tui_test.py:177-201](), [examples/tui/README.md:1-161]()

---

## 演示应用（`examples/console` 和 `examples/tui`）

### 控制台演示（`examples/console`）
控制台演示展示了带工具使用和工作区集成的交互式智能体执行。它使用 `launch_console()` 启动一个 REPL [src/agentscope/console/_console.py:105-169]()。

运行控制台演示：
```bash
export DASHSCOPE_API_KEY=sk-...
python examples/console/main.py
```

Sources: [src/agentscope/console/_console.py:105-169]()

### TUI 演示（`examples/tui`）
TUI 演示（`examples/tui/main.py`）实例化一个智能体，配备 `LocalWorkspace`、`AskUser` 工具、技能和模型流式输出，然后启动 Textual 界面 [examples/tui/README.md:1-161](), [examples/tui/main.py:20-56]()。

TUI 演示中的控制方式：
*   `Enter`：发送当前消息（`Shift+Enter` 插入换行）[examples/tui/README.md:18]()
*   `Ctrl+C`：中断当前正在运行的回复 [examples/tui/README.md:19]()
*   `↑`/`↓` 和 `Enter`：在 HITL 提示或 `AskUser` 表单中导航并确认操作 [examples/tui/README.md:20-24]()
*   `/exit`：退出 TUI 会话 [examples/tui/README.md:27]()

Sources: [examples/tui/README.md:1-161](), [examples/tui/main.py:1-56]()

---

---

<!-- 10 -->
# 10 RAG 系统
AgentScope 中的检索增强生成（RAG）系统提供了一个模块化框架，用于借助外部语料增强智能体的能力。它支持两种主要运行模式：**库模式（Library Mode）**，开发者直接在本地脚本中组合核心流水线 [examples/rag/README.md:3-3]()；以及**服务模式（Service Mode）**，通过分布式服务层管理知识，并具备异步后台索引和 RESTful API。

有关深入技术细节，请参阅子页面：
- RAG 核心流水线：参见 [RAG 核心流水线](#10.1)
- 向量存储后端：参见 [向量存储后端](#10.2)
- RAG 服务层：参见 [RAG 服务层](#10.3)
- RAGMiddleware：参见 [RAGMiddleware](#10.4)

---

## 1. 系统架构与核心组件

RAG 架构通过专用组件将原始文本和文件映射为稠密向量嵌入，从而在非结构化文档数据与智能体推理之间建立桥梁。

### 图 1：RAG 自然语言到代码实体映射
```mermaid
graph TD
    subgraph NaturalLanguageSpace["Natural Language Space"]
        Doc["Documents(PDF,PPTX,XLSX,DOCX,TXT)"]
        Query["UserQuery"]
        Context["RetrievedContext"]
    end

    subgraph CodeEntitySpaceLibraryMode["Code Entity Space (Library Mode)"]
        ParserBase["ParserBase(PDFParser,ExcelParser,WordParser,ImageParser)"]
        ChunkerBase["ChunkerBase(ApproxTokenChunker)"]
        VectorStoreBase["VectorStoreBase(QdrantStore,MilvusLiteStore,MongoDBStore,ElasticsearchStore)"]
        KnowledgeBase["KnowledgeBase"]
    end

    subgraph CodeEntitySpaceServiceMode["Code Entity Space (Service Mode)"]
        KBS["KnowledgeBaseService"]
        Worker["IndexWorker"]
        Router["knowledge_base_router"]
        Blob["BlobStoreBase(LocalBlobStore,S3BlobStore)"]
    end

    Doc --> ParserBase
    ParserBase --> ChunkerBase
    ChunkerBase --> VectorStoreBase
    KnowledgeBase --> VectorStoreBase
    Query --> KnowledgeBase
    KnowledgeBase --> Context
    
    Router --> KBS
    KBS --> Worker
    KBS --> Blob
    Worker --> VectorStoreBase
```
来源：[src/agentscope/rag/__init__.py:4-28]()、[src/agentscope/rag/_vdb/__init__.py:4-13]()、[examples/rag/README.md:1-10]()

`agentscope.rag` 中定义的核心构建块负责管理数据容器和处理单元：

| 组件 | 代码实体 | 职责 |
| :--- | :--- | :--- |
| **门面** | `KnowledgeBase` | 用于索引和搜索的高层接口 [src/agentscope/rag/__init__.py:28-28]()。 |
| **解析器** | `ParserBase` | 从异构文件格式中提取内容 [src/agentscope/rag/__init__.py:9-17]()。 |
| **分块器** | `ChunkerBase` | 将文本切分为片段（例如 `ApproxTokenChunker`）[src/agentscope/rag/__init__.py:4-4]()。 |
| **存储** | `VectorStoreBase` | 管理向量嵌入和元数据 [src/agentscope/rag/_vdb/__init__.py:4-13]()。 |
| **数据模型** | `Section`、`Chunk`、`VectorRecord`、`VectorSearchResult`、`DocumentSummary` | 用于文档区段、分块和向量记录的结构化容器 [src/agentscope/rag/__init__.py:5-24]()。 |

来源：[src/agentscope/rag/__init__.py:4-51]()、[src/agentscope/rag/_vdb/__init__.py:4-24]()

有关库模式流水线的实现细节，参见 [RAG 核心流水线](#10.1)。有关向量存储后端（`QdrantStore` [src/agentscope/rag/_vdb/__init__.py:24]()、`MilvusLiteStore` [src/agentscope/rag/_vdb/__init__.py:21-21]()、`MongoDBStore` [src/agentscope/rag/_vdb/__init__.py:24]()、`ElasticsearchStore` [src/agentscope/rag/_vdb/__init__.py:20-20]()）的信息，参见 [向量存储后端](#10.2)。

---

## 2. 向量存储后端概览

AgentScope 将向量操作抽象到 `VectorStoreBase` 之后，从而可根据基础设施需求无缝集成各种向量数据库。

- **Qdrant**：通过 `QdrantStore` 支持内存（`:memory:`）和持久化客户端存储 [src/agentscope/rag/_vdb/__init__.py:24]()。
- **Milvus Lite**：通过 `MilvusLiteStore` 提供由本地文件支持的向量数据库 [src/agentscope/rag/_vdb/__init__.py:21-21]()。
- **MongoDB**：通过 `MongoDBStore` 利用 MongoDB Vector Search（`$vectorSearch`）[src/agentscope/rag/_vdb/__init__.py:24]()。
- **Elasticsearch**：通过 `ElasticsearchStore` 提供具有近似 kNN 搜索的稠密向量索引 [src/agentscope/rag/_vdb/__init__.py:20-20]()、[src/agentscope/rag/_vdb/_elasticsearch.py:20-31]()。

有关详细配置参数、连接字符串和后端特定要求，参见 [向量存储后端](#10.2)。

来源：[src/agentscope/rag/_vdb/__init__.py:4-24]()、[src/agentscope/rag/_vdb/_elasticsearch.py:20-31]()

---

## 3. 面向服务的 RAG 层

面向多租户和生产环境，AgentScope 提供了一种服务层实现，可卸载繁重的索引任务，并通过 `knowledge_base_router` 管理文档持久化。

*   **KnowledgeBaseService**：通过 HTTP 协调文档 CRUD 生命周期和搜索操作。
*   **异步索引**：利用 `IndexWorker` 和 `IndexSweeper` 在后台解析和嵌入文件，而不阻塞执行线程。
*   **Blob 存储**：`BlobStoreBase` 实现（`LocalBlobStore` 或 `S3BlobStore`）负责处理上传资产的原始字节存储。
*   **管理**：`KnowledgeBaseManagerBase`（例如 `CollectionPerKbManager`）处理集合映射和维度策略。

有关架构细节、端点规范和 Web UI 集成，参见 [RAG 服务层](#10.3)。

来源：[pyproject.toml:67-74]()、[pyproject.toml:79-84]()

---

## 4. 通过 RAGMiddleware 实现智能体集成

与智能体推理循环的集成通过 `RAGMiddleware` 实现。知识库可以以两种运行模式暴露给智能体：

1.  **静态模式**：根据用户提示自动检索上下文，并在智能体推理之前将其作为 `HintBlock` 注入 [examples/rag/README.md:8-8]()。
2.  **智能体模式（Agentic Mode）**：暴露 `search_knowledge` 工具，使智能体能够动态决定何时检索以及检索什么 [examples/rag/README.md:8-8]()。

### 图 2：智能体与 RAG 交互流程
```mermaid
sequenceDiagram
    participant Agent as "Agent"
    participant RAGMiddleware as "RAGMiddleware"
    participant KnowledgeBase as "KnowledgeBase"
    participant VectorStoreBase as "VectorStoreBase"

    Agent->>RAGMiddleware: "on_reasoning()"
    RAGMiddleware->>KnowledgeBase: "search(query, top_k)"
    KnowledgeBase->>VectorStoreBase: "search(collection, query_vector, top_k)"
    VectorStoreBase-->>KnowledgeBase: "list[VectorSearchResult]"
    KnowledgeBase-->>RAGMiddleware: "list[Chunk]"
    RAGMiddleware->>Agent: "Inject HintBlock"
    Note over Agent: "Agent reasons with retrieved context"
```
来源：[src/agentscope/rag/__init__.py:28-28]()、[examples/rag/README.md:7-8]()

有关配置参数、`SearchConfig` 规范和事件发射的信息，参见 [RAGMiddleware](#10.4)。

来源：[src/agentscope/rag/__init__.py:28-28]()、[examples/rag/README.md:7-8]()

---

## 5. 依赖与安装

使用 RAG 框架需要安装 `pyproject.toml` 中声明的相应可选依赖附加项。

| 附加项 | 用途 | 依赖 |
| :--- | :--- | :--- |
| `rag` | 文档解析器 | `pypdf`、`python-pptx`、`python-docx`、`openpyxl`、`pandas` [pyproject.toml:137-144]() |
| `vdb-qdrant` | Qdrant 向量存储 | `qdrant-client` [pyproject.toml:128-128]() |
| `vdb-milvus` | Milvus Lite 存储 | `pymilvus`、`milvus-lite` [pyproject.toml:129-132]() |
| `vdb-mongodb` | MongoDB 向量搜索 | `pymongo>=4.7` [pyproject.toml:133-133]() |
| `vdb-elasticsearch` | Elasticsearch 后端 | `elasticsearch[async]` [pyproject.toml:134-134]() |
| `storage-s3` | 兼容 S3 的 Blob 存储 | `aioboto3` [pyproject.toml:84-84]() |

```bash
# Example installation for full RAG and local vector store support
pip install "agentscope[rag,vdb-milvus]"
```

来源：[pyproject.toml:84-84]()、[pyproject.toml:128-144]()、[examples/rag/README.md:12-32]()

---

---

<!-- 10.1 -->
# 10.1 RAG 核心流水线
本文档的目的和范围是提供 AgentScope 2.0 中检索增强生成（RAG）核心流水线的全面技术规范。这包括 `KnowledgeBase` 门面 [src/agentscope/rag/_knowledge.py:44-64]()、实现 `ParserBase` 的二进制和文本文件解析器、扩展 `ChunkerBase` 并由 `ApproxTokenChunker` 实现的 token 感知分块器、通过 `VectorStoreBase` 提供的异步向量数据库抽象、标准 Pydantic 数据容器，以及库模式 RAG 示例。

来源：[src/agentscope/rag/_knowledge.py:44-64]()

## 架构概览

RAG 核心流水线建立了一个确定性的数据转换架构，该架构摄入原始文档，将其转换为文本和多模态区段，切分为受 token 限制的分块，计算稠密嵌入，并将它们持久化到异步向量数据库集合中。

### 自然语言到代码实体映射：摄入流水线

下图将自然语言通道的文档解析和分块阶段与其对应的代码实体联系起来。

**解析器与分块器数据映射**
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        Doc["RawDocument(.pdf,.txt,.pptx,.docx,.xlsx)"]
    end

    subgraph "CodeEntitySpaceProcessing"
        Parser["ParserBase.parse()"]
        Chunker["ChunkerBase.chunk()"]
    end

    subgraph "DataContainers"
        Sect["Section"]
        Chk["Chunk"]
    end

    Doc --> Parser
    Parser --> Sect
    Sect --> Chunker
    Chunker --> Chk

    style Parser stroke-width:2px
    style Chunker stroke-width:2px
```
来源：[src/agentscope/rag/_knowledge.py:44-64]()、[src/agentscope/rag/_vdb/_vector_store.py:28-52]()

### 自然语言到代码实体映射：存储与检索

下图将向量存储操作和查询执行映射到支撑它们的代码实体。

**KnowledgeBase 与 VectorStore 映射**
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        Qry["UserQueryString"]
        DocChk["ChunkPayload"]
    end

    subgraph "CodeEntitySpaceProcessing"
        KB["KnowledgeBase.search()"]
        Embed["EmbeddingModelBase.embed()"]
        VDB["VectorStoreBase.search()"]
    end

    subgraph "DataContainers"
        Rec["VectorRecord"]
        Res["VectorSearchResult"]
    end

    Qry --> Embed
    Embed --> KB
    KB --> VDB
    DocChk --> Rec
    Rec --> VDB
    VDB --> Res

    style KB stroke-width:4px
    style VDB stroke-width:2px
```
来源：[src/agentscope/rag/_knowledge.py:44-64]()、[src/agentscope/rag/_vdb/_vector_store.py:28-102]()

## KnowledgeBase 门面

`KnowledgeBase` 类充当 RAG 操作的中央协调门面 [src/agentscope/rag/_knowledge.py:44-64]()。它将嵌入模型（`EmbeddingModelBase`）与向量存储集合（`VectorStoreBase`）绑定，并通过 `metadata_filter` 支持可选的租户负载范围限定 [src/agentscope/rag/_knowledge.py:74-126]()。

`KnowledgeBase` 上的关键方法：
* `ensure_collection()`：在首次使用时幂等地创建底层向量集合 [src/agentscope/rag/_knowledge.py:163-165]()。
* `search()`：对查询字符串进行嵌入，并针对绑定的集合执行向量相似度搜索 [src/agentscope/rag/_knowledge.py:44-64]()。
* `insert_document()`：解析、分块、嵌入文档区段，并将其 upsert 到向量存储中。

来源：[src/agentscope/rag/_knowledge.py:44-165]()

## 数据容器

AgentScope 定义了严格的 Pydantic 数据容器，用于在流水线边界之间传递状态：

| 类 | 作用 | 描述 |
| :--- | :--- | :--- |
| `Section` | 解析输出 | 表示从文档中提取的连续逻辑内容块 [src/agentscope/rag/_document.py:5-8]()。 |
| `Chunk` | 分块输出 | 派生自 `Section` 的片段，包含 `content`（`TextBlock`）、源标识符、`chunk_index` 和 `total_chunks` [src/agentscope/rag/_document.py:5-8]()。 |
| `VectorRecord` | 存储单元 | 将数值 `vector` 与 `document_id` 以及底层 `Chunk` 配对，用于数据库插入 [src/agentscope/rag/_vdb/_vector_store.py:28-52]()。 |
| `VectorSearchResult` | 检索输出 | 保存匹配的 `Chunk`、归一化相关性 `score` 和 `document_id` [src/agentscope/rag/_vdb/_vector_store.py:53-76]()。 |
| `DocumentSummary` | 文档元数据 | 已索引文档的轻量级摘要，包括 `document_id`、源名称、`chunk_count` 和 `metadata` [src/agentscope/rag/_vdb/_vector_store.py:78-102]()。 |

来源：[src/agentscope/rag/_document.py:5-8]()、[src/agentscope/rag/_vdb/_vector_store.py:28-102]()

## ParserBase 实现

解析器继承 `ParserBase` [src/agentscope/rag/_parser/_base.py:1-25]()，将二进制文件或原始流转换为有序的 `Section` 对象列表。

*   **`TextParser`**：摄入纯文本文件和原始字符串 [src/agentscope/rag/_parser/__init__.py:8-10]()。
*   **`PDFParser`**：使用 `pypdf` 从 PDF 文件中提取文本 [src/agentscope/rag/_parser/_pdf.py:66-73]()，每页返回一个 `Section` [src/agentscope/rag/_parser/_pdf.py:80-88]()。
*   **`PPTParser`**：使用 `_iter_shapes()` 逐张幻灯片遍历 PowerPoint 演示文稿（`.pptx`），以处理文本、表格（`_table_to_markdown()`、`_table_to_json()`）和嵌入图像（`_extract_image_data()`）[src/agentscope/rag/_parser/_ppt.py:32-120]()。
*   **`WordParser`**：通过 `_extract_text_from_paragraph()`、`_extract_table_data()` 和图像块提取来解析 `.docx` 文件，并处理嵌套的 VML 形状和绘图节点 [src/agentscope/rag/_parser/_word.py:38-181]()。
*   **`ExcelParser`**：通过 `openpyxl` 和 `pandas` 读取工作簿（`.xlsx`/`.xls`），将工作表转换为 markdown 或 JSON 表格，并通过 `_extract_images_from_worksheet()` 提取基于锚点的工作表图像 [src/agentscope/rag/_parser/_excel.py:145-194]()。
*   **`ImageParser`**：处理图像以用于多模态 RAG 任务 [src/agentscope/rag/_parser/__init__.py:5-7]()。

来源：[src/agentscope/rag/_parser/_base.py:1-25]()、[src/agentscope/rag/_parser/_word.py:38-181]()、[src/agentscope/rag/_parser/_ppt.py:32-120]()、[src/agentscope/rag/_parser/_excel.py:145-194]()、[src/agentscope/rag/_parser/_pdf.py:66-73]()

## ChunkerBase 与 ApproxTokenChunker

分块器实现继承 `ChunkerBase`，将 `Section` 实例切分为符合 LLM 上下文要求的 `Chunk` 对象，且不跨越区段边界 [src/agentscope/rag/_chunker/_base.py:26-54]()。
*   **`ApproxTokenChunker`**：通过 UTF-8 字节长度除法启发式地估算 token 长度，以将文本流分组为分块，同时管理滑动重叠窗口，并将 `DataBlock` 实例原样传递 [src/agentscope/rag/_chunker/_approx_token_chunker.py:20-67]()。

来源：[src/agentscope/rag/_chunker/_base.py:26-54]()、[src/agentscope/rag/_chunker/_approx_token_chunker.py:20-67]()

## VectorStoreBase 与后端

`VectorStoreBase` 为向量索引、集合生命周期管理和相似度搜索提供异步抽象 [src/agentscope/rag/_vdb/_vector_store.py:104-194]()。

具体数据库后端：
*   **`QdrantStore`**：封装 `AsyncQdrantClient`，支持内存（`:memory:`）、本地磁盘（`path`）和远程服务器（`url`）部署，并使用确定性点 ID [src/agentscope/rag/_vdb/_qdrant.py:32-57]()。
*   **`MilvusLiteStore`**：利用 `pymilvus` 和 `MilvusClient` 进行本地基于文件的向量存储（`.db`），支持 `COSINE`、`IP` 和 `L2` 度量，并自动初始化集合 [src/agentscope/rag/_vdb/_milvus_lite.py:26-44]()。
*   **`MongoDBStore`**：使用 `pymongo.AsyncMongoClient` 实现 MongoDB Vector Search（`$vectorSearch`），支持负载元数据过滤和声明的 `filter_fields` [src/agentscope/rag/_vdb/_mongodb.py:31-63]()。
*   **`ElasticsearchStore`**：集成 Elasticsearch，用于具有批量操作的稠密向量近似最近邻查询 [src/agentscope/rag/_vdb/_elasticsearch.py:20-32]()。它使用 `num_candidates` 控制 HNSW 搜索性能，并使用 `refresh` 控制写入策略 [src/agentscope/rag/_vdb/_elasticsearch.py:33-58]()。

来源：[src/agentscope/rag/_vdb/_vector_store.py:104-194]()、[src/agentscope/rag/_vdb/_qdrant.py:32-57]()、[src/agentscope/rag/_vdb/_milvus_lite.py:26-44]()、[src/agentscope/rag/_vdb/_mongodb.py:31-63]()、[src/agentscope/rag/_vdb/_elasticsearch.py:20-58]()

## 流水线数据流与序列

以下序列图概述了文档索引和向量相似度搜索期间组件之间的执行流程，将自然语言摄入映射到存储的向量记录。

**索引与搜索序列**
```mermaid
sequenceDiagram
    participant User
    participant KB as "KnowledgeBase"
    participant P as "ParserBase"
    participant C as "ChunkerBase"
    participant M as "EmbeddingModelBase"
    participant V as "VectorStoreBase"

    User->>KB: "index_file(file_path)"
    KB->>P: "parse(file_path)"
    P-->>KB: "List[Section]"
    KB->>C: "chunk(sections)"
    C-->>KB: "List[Chunk]"
    KB->>M: "embed(chunk_texts)"
    M-->>KB: "List[vectors]"
    KB->>V: "insert(VectorRecords)"
    
    User->>KB: "search(query, top_k)"
    KB->>M: "embed(query)"
    M-->>KB: "query_vector"
    KB->>V: "search(query_vector, top_k)"
    V-->>KB: "List[VectorSearchResult]"
    KB-->>User: "List[VectorSearchResult]"
```
来源：[src/agentscope/rag/_knowledge.py:44-165]()、[src/agentscope/rag/_vdb/_vector_store.py:104-194]()

## RAG 使用示例

`examples/rag/` 下的示例展示了库模式用法：
*   **手动组合**：组合解析器、分块器、嵌入模型和向量存储（`QdrantStore`、`MilvusLiteStore`、`MongoDBStore`、`ElasticsearchStore`）以解析和查询文件 [examples/rag/README.md:3-10]()。
*   **智能体集成**：通过 `RAGMiddleware` 将 `KnowledgeBase` 实例绑定到智能体，支持**静态模式**（自动注入上下文提示块）和**智能体模式**（动态 `search_knowledge` 工具调用）[examples/rag/README.md:8-8]()。

来源：[examples/rag/README.md:1-10]()

---

---

<!-- 10.2 -->
# 10.2 向量存储后端
本页介绍 AgentScope 中用于检索增强生成（RAG）的所有 `VectorStoreBase` 实现：`QdrantStore`、`MilvusLiteStore`、`MongoDBStore` 和 `ElasticsearchStore`，以及它们对应的可选依赖附加项 [src/agentscope/rag/__init__.py:18-27]()。

来源：[src/agentscope/rag/__init__.py:18-27]()

---

## QdrantStore

`QdrantStore` 为 Qdrant 这一向量相似度搜索引擎提供异步接口，利用 `AsyncQdrantClient` 实现非阻塞执行 [src/agentscope/rag/_vdb/_qdrant.py:4-7]()。

### 可选依赖
要使用 `QdrantStore`，请安装 `vdb-qdrant` 可选依赖 [pyproject.toml:127-127]()：
```bash
pip install "agentscope[vdb-qdrant]"
```
这会安装 `qdrant-client` 包 [pyproject.toml:127-127]()。

来源：[pyproject.toml:127-127]()

### 初始化与配置
`QdrantStore` 可以使用 `location`、`url` 或 `path` 参数初始化，以指定实例模式（内存、本地文件或远程服务器），并支持 `api_key` 和自定义 `distance` 度量 [src/agentscope/rag/_vdb/_qdrant.py:58-93]()。

```python
from agentscope.rag import QdrantStore

store = QdrantStore(location=":memory:")
```

`get_client()` 方法会延迟创建并缓存 `AsyncQdrantClient` [src/agentscope/rag/_vdb/_qdrant.py:95-112]()。

来源：[src/agentscope/rag/_vdb/_qdrant.py:58-112]()

### 数据流与架构

标题：“QdrantStore 数据流”
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["SourceDocumentChunks"] --> CH["Chunk"]
    end

    subgraph "CodeEntitySpace"
        CH --> VR["VectorRecord"]
        VR --> QS["QdrantStore.insert"]
        QS --> AQ["AsyncQdrantClient.upsert"]
    end

    subgraph "StorageSpace"
        AQ --> DB["QdrantCollectionPoints"]
    end
```
来源：[src/agentscope/rag/_vdb/_qdrant.py:183-201]()、[src/agentscope/rag/_vdb/_vector_store.py:28-51]()

---

## MilvusLiteStore

`MilvusLiteStore` 专为本地开发和轻量级 RAG 工作负载设计，由 `pymilvus` `MilvusClient` 提供支持，在 Python 进程内运行 Milvus Lite [src/agentscope/rag/_vdb/_milvus_lite.py:2-7]()。

### 可选依赖
使用 `vdb-milvus` 安装 [pyproject.toml:129-132]()：
```bash
pip install "agentscope[vdb-milvus]"
```
这会安装 `pymilvus` 和 `milvus_lite` [pyproject.toml:129-132]()。

来源：[pyproject.toml:129-132]()

### 初始化与 Schema
使用本地 `.db` 文件路径或远程端点 URI 初始化 [src/agentscope/rag/_vdb/_milvus_lite.py:45-77]()。集合包含 `id`、`vector`、`document_id`、`chunk` 和 `metadata` 的 schema 字段 [src/agentscope/rag/_vdb/_milvus_lite.py:133-160]()。

标题：“MilvusLiteStore 插入流程”
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["RawDocumentText"] --> CH["Chunk"]
    end

    subgraph "CodeEntitySpace"
        CH --> VR["VectorRecord"]
        VR --> MLS["MilvusLiteStore.insert"]
        MLS --> MC["MilvusClient.insert"]
    end

    subgraph "StorageSpace"
        MC --> DB["SQLiteBackedMilvusFile"]
    end
```
来源：[src/agentscope/rag/_vdb/_milvus_lite.py:108-175]()、[src/agentscope/rag/_vdb/_milvus_lite.py:195-201]()、[src/agentscope/rag/_vdb/_vector_store.py:28-51]()

---

## MongoDBStore

`MongoDBStore` 通过 `pymongo.AsyncMongoClient` 与 MongoDB Vector Search 集成 [src/agentscope/rag/_vdb/_mongodb.py:2-6]()。

### 可选依赖
使用 `vdb-mongodb` 安装 [pyproject.toml:133-133]()：
```bash
pip install "agentscope[vdb-mongodb]"
```
这会安装 `pymongo>=4.7` [pyproject.toml:133-133]()。

来源：[pyproject.toml:133-133]()

### 初始化与配置
需要 `uri`、`database` 以及用于元数据过滤的已声明 `filter_fields` [src/agentscope/rag/_vdb/_mongodb.py:65-99]()。

标题：“MongoDBStore 搜索流程”
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        Q["UserQueryText"] --> EM["EmbeddingModelBase.embed_text"]
    end

    subgraph "CodeEntitySpace"
        EM --> QV["QueryVector"]
        QV --> MS["MongoDBStore.search"]
        MS --> AC["AsyncMongoClient.aggregate"]
    end

    subgraph "StorageSpace"
        AC --> DB["MongoDBAtlasOrReplicaSet"]
    end
```
来源：[src/agentscope/rag/_vdb/_mongodb.py:65-122]()、[src/agentscope/rag/_vdb/_mongodb.py:250-258]()

---

## ElasticsearchStore

`ElasticsearchStore` 使用 `AsyncElasticsearch` 在 Elasticsearch 稠密向量索引上提供向量搜索能力 [src/agentscope/rag/_vdb/_elasticsearch.py:2-27]()。

### 可选依赖
使用 `vdb-elasticsearch` 安装 [pyproject.toml:134-134]()：
```bash
pip install "agentscope[vdb-elasticsearch]"
```
这会安装 `elasticsearch[async]>=8.12` [pyproject.toml:134-134]()。

来源：[pyproject.toml:134-134]()

### 初始化与配置
使用 `hosts`、`num_candidates`、`refresh` 和可选的 `client_kwargs` 初始化 [src/agentscope/rag/_vdb/_elasticsearch.py:33-64]()。

标题：“ElasticsearchStore 数据流”
```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL["DocumentChunkText"] --> CH["Chunk"]
    end

    subgraph "CodeEntitySpace"
        CH --> VR["VectorRecord"]
        VR --> ES["ElasticsearchStore.insert"]
        ES --> AE["AsyncElasticsearch.bulk"]
    end

    subgraph "StorageSpace"
        AE --> DB["ElasticsearchIndex"]
    end
```
来源：[src/agentscope/rag/_vdb/_elasticsearch.py:33-76]()、[src/agentscope/rag/_vdb/_elasticsearch.py:119-161]()、[src/agentscope/rag/_vdb/_vector_store.py:28-51]()

---

## 可选依赖附加项参考

| 向量存储后端 | pyproject.toml 附加项 | 包要求 | 源类 |
| --- | --- | --- | --- |
| Qdrant | `vdb-qdrant` [pyproject.toml:127-127]() | `qdrant-client` | `QdrantStore` [src/agentscope/rag/_vdb/_qdrant.py:32-32]() |
| Milvus Lite | `vdb-milvus` [pyproject.toml:129-132]() | `pymilvus>=2.4.0`、`milvus-lite>=3.1.0` | `MilvusLiteStore` [src/agentscope/rag/_vdb/_milvus_lite.py:26-26]() |
| MongoDB | `vdb-mongodb` [pyproject.toml:133-133]() | `pymongo>=4.7` | `MongoDBStore` [src/agentscope/rag/_vdb/_mongodb.py:31-31]() |
| Elasticsearch | `vdb-elasticsearch` [pyproject.toml:134-134]() | `elasticsearch[async]>=8.12` | `ElasticsearchStore` [src/agentscope/rag/_vdb/_elasticsearch.py:20-20]() |

来源：[pyproject.toml:127-134]()、[src/agentscope/rag/_vdb/__init__.py:1-24]()

---

---

<!-- 10.3 -->
# 10.3 RAG 服务层
RAG 服务层为检索增强生成提供了一个生产就绪的多租户编排环境。RAG 核心流水线负责库模式的解析和搜索逻辑，而服务层则管理文档生命周期、通过消息总线进行异步索引、向量集合的持久化存储以及原始文档 Blob 管理。

来源：[src/agentscope/app/_service/_knowledge_base.py:2-19]()

---

## 1. 架构概览与组件映射

服务层构建在分布式任务队列模型之上，将 HTTP 请求（例如文档上传）与计算密集型的嵌入和索引任务解耦。

### 核心服务组件

1.  **`KnowledgeBaseService`**：协调持久化、Blob 存储、消息总线分发和资源访问策略 [src/agentscope/app/_service/_knowledge_base.py:58-77]()。
2.  **`KnowledgeBaseManagerBase` / `CollectionPerKbManager`**：管理逻辑知识库与物理向量存储集合之间的映射 [src/agentscope/app/rag/knowledge_base_manager/_collection_per_kb.py:31-38]()。
3.  **`BlobStoreBase` / `LocalBlobStore`**：持久存储抽象，在上传后保存原始文档字节，直到索引完成 [src/agentscope/app/rag/blob_store/__init__.py:1-12]()。
4.  **`IndexWorker` 与 `IndexSweeper`**：驱动解析、分块和嵌入的后台工作进程 [src/agentscope/app/_service/_index_worker.py:105-113]()，受存储支持的租约保护，并由 `IndexSweeper` 管理以处理崩溃的工作进程。

### RAG 服务实体映射（自然语言空间到代码实体空间）

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL_Create["CreateKnowledgeBase"]
        NL_Upload["UploadDocument"]
        NL_Search["VectorSimilaritySearch"]
    end

    subgraph "CodeEntitySpace"
        R1["POST_/knowledge_bases"] --> KB_S["KnowledgeBaseService.create_knowledge_base"]
        R2["POST_/knowledge_bases/{id}/documents"] --> KB_S["KnowledgeBaseService.upload_document"]
        R3["POST_/knowledge_bases/{id}/search"] --> KB_S["KnowledgeBaseService.search_knowledge_base"]
        
        KB_S --> BUS["enqueue_index_task"]
        KB_S -- "saves bytes to" --> BLOB["BlobStoreBase"]
        
        WORKER["IndexWorker.process"] -- "consumes via" --> CONSUMER["IndexTaskConsumer"]
        SWEEPER["IndexSweeper"] -- "polls" --> STORAGE["StorageBase"]
        SWEEPER -- "re-enqueues to" --> BUS
    end

    NL_Create --> R1
    NL_Upload --> R2
    NL_Search --> R3
```
来源：[src/agentscope/app/_service/_knowledge_base.py:70-115]()、[src/agentscope/app/_service/_index_worker.py:4-22]()、[src/agentscope/app/_router/_knowledge_base.py:69-87]()

### 后台工作进程架构桥接

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL_Bootstrap["BootstrapWorkerDeployment"]
        NL_TaskExecution["ExecuteIndexingPipeline"]
    end

    subgraph "CodeEntitySpace"
        B["agentscope.app.rag.index_worker.__main__.main"] --> R["_resolve(AGENTSCOPE_WORKER_BOOTSTRAP)"]
        R --> RUN["run_worker"]
        RUN --> WORKER_CLASS["IndexWorker"]
        WORKER_CLASS --> NORM["_build_parser_registry"]
        WORKER_CLASS --> PROC["IndexWorker.process"]
        PROC --> LEASE["acquire_knowledge_document_lease"]
        PROC --> PIPE["IndexWorker._run_pipeline"]
    end

    NL_Bootstrap --> B
    NL_TaskExecution --> PROC
```
来源：[src/agentscope/app/rag/index_worker/__main__.py:53-107]()、[src/agentscope/app/_service/_index_worker.py:46-113]()

---

## 2. 文档生命周期与异步索引

当通过 `knowledge_base_router` 上传文档时，服务模式编排可确保处理异步进行，而不会阻塞 API 线程。

### 上传与索引流水线

1.  **摄入**：`KnowledgeBaseService.upload_document` 接收文件流，将原始字节保存到 `BlobStoreBase`，并创建一个状态为 `pending` 的 `KnowledgeDocumentRecord` [src/agentscope/app/_service/_knowledge_base.py:236-283]()。
2.  **任务分发**：通过 `enqueue_index_task` 将任务发布到 `MessageBus` [src/agentscope/app/_service/_knowledge_base.py:91-96]()。
3.  **消费**：`IndexTaskConsumer` 从队列中取出任务并调用 `IndexWorker.process` [src/agentscope/app/_service/_index_worker.py:105-113]()。
4.  **处理**：工作进程将文档依次转换为 `parsing`、`chunking` 和 `indexing` 状态 [src/agentscope/app/_service/_index_worker.py:10-15]()。它通过存储 CAS 获取处理租约，以强制执行互斥 [src/agentscope/app/_service/_index_worker.py:7-8]()。
5.  **解析器规范化**：`_build_parser_registry` 接受列表（使用后者优先的覆盖规则扩展 `supported_media_types`）或字典（原样自定义路由表）[src/agentscope/app/_service/_index_worker.py:46-102]()。内容类型会被规范化并去除参数 [tests/index_worker_content_type_test.py:120-128]()。
6.  **完成**：工作进程嵌入分块，并通过 `KnowledgeBase` 将其写入向量存储，同时将记录更新为 `ready` 或 `error` [src/agentscope/app/_service/_index_worker.py:10-15]()。

### 索引数据流

```mermaid
sequenceDiagram
    participant Client as "Client"
    participant Router as "knowledge_base_router"
    participant KB_Service as "KnowledgeBaseService"
    participant Bus as "MessageBus"
    participant Worker as "IndexWorker"
    participant KB_Core as "KnowledgeBase"

    Client->>Router: "POST /documents (Upload)"
    Router->>KB_Service: "upload_document()"
    KB_Service->>KB_Service: "Persist KnowledgeDocumentRecord (pending)"
    KB_Service->>Bus: "enqueue_index_task()"
    KB_Service-->>Client: "201 Created (document_id)"

    loop Background Processing
        Worker->>Bus: "Consume Task"
        Worker->>Worker: "acquire_lease()"
        Worker->>Worker: "Set status='parsing'"
        Worker->>Worker: "Parse & Chunk"
        Worker->>KB_Core: "insert_document()"
        KB_Core->>Worker: "Success"
        Worker->>Worker: "Set status='ready', chunk_count=N"
        Worker->>Worker: "release_lease()"
    end
```
来源：[src/agentscope/app/_service/_index_worker.py:4-22]()、[src/agentscope/app/_service/_knowledge_base.py:236-283]()、[tests/index_worker_lease_test.py:140-150]()

### 租约与心跳机制

为防止工作进程挂起或崩溃时发生重复处理：
*   **获取**：在运行流水线之前，工作进程在存储中获取租约 [tests/index_worker_lease_test.py:32-38]()。
*   **心跳**：后台任务通过 `renew_knowledge_document_lease` 定期续租 [tests/index_worker_lease_test.py:40-49]()。
*   **取消**：如果租约续期返回 `False`（表明租约已被 `IndexSweeper` 认领），工作进程会立即中止执行 [tests/index_worker_lease_test.py:140-147]()。工作进程还会将文档标记为 `error` 状态，并包含原因“Lost lease” [tests/index_worker_lease_test.py:173-176]()。

来源：[src/agentscope/app/_service/_index_worker.py:4-22]()、[tests/index_worker_lease_test.py:1-77]()

---

## 3. 服务组件与存储层

### `KnowledgeBaseService` 与 `CollectionPerKbManager`

*   `KnowledgeBaseService` 充当 CRUD 操作、搜索路由和生命周期状态的服务模式编排器 [src/agentscope/app/_service/_knowledge_base.py:58-67]()。
*   `CollectionPerKbManager` 为每个知识库创建专用向量集合（`kb_<uuid>`），并实现 `DimensionPolicy` 契约 [src/agentscope/app/rag/knowledge_base_manager/_collection_per_kb.py:31-97]()。

### BlobStore 基类与实现

上传期间，原始文件通过 `BlobStoreBase` 实现（`LocalBlobStore` 和 `S3BlobStore`）持久化，并以 1 MiB 块（`_READ_CHUNK`）流式传输数据，以防止内存耗尽 [src/agentscope/app/_service/_index_worker.py:41-43]()。

来源：[src/agentscope/app/_service/_knowledge_base.py:70-115]()、[src/agentscope/app/rag/knowledge_base_manager/_collection_per_kb.py:31-97]()

---

## 4. REST 端点（`knowledge_base_router`）

HTTP API 在 `/knowledge_bases` 下暴露端点，这些端点直接映射到 `KnowledgeBaseService` 方法：

| 端点 | 方法 | 描述 |
| :--- | :--- | :--- |
| `/knowledge_bases/` | `POST` | 创建新的知识库 [src/agentscope/app/_router/_knowledge_base.py:76-87]() |
| `/knowledge_bases/` | `GET` | 分页列出可见的知识库 |
| `/knowledge_bases/{id}/documents` | `POST` | 上传文档以进行后台索引 |
| `/knowledge_bases/{id}/documents` | `GET` | 分页列出已上传的文档 |
| `/knowledge_bases/{id}/search` | `POST` | 对知识库执行向量相似度搜索 |

来源：[src/agentscope/app/_router/_knowledge_base.py:69-87]()

---

## 5. 前端集成与 Web UI 面板

基于 React 的 Web UI 提供用于管理知识库和监控文档流水线的工具：

*   **`KnowledgeDocumentsPanel`**：使用 `useKnowledgeDocuments` 渲染服务端文档和进行中的上传任务的组合视图 [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:31-38]()、[examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:16-47]()。
    *   它定义了一个 `Row` 类型，用于表示服务端文档（`kind: 'server'`）或本地上传任务（`kind: 'local'`）[examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:36-38]()。
    *   `StatusBadge` 组件以可视方式指示上传或索引过程的当前阶段，包括 `queued`、`uploading`、`pending`、`parsing`、`chunking`、`indexing`、`ready`、`error` 和 `cancelled` [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:54-90]()。
    *   进度要么以字节级形式显示（适用于 `uploading`），要么根据其他状态以粗略的阶段推导值显示 [examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:125-149]()。
*   **`DocumentDetailDrawer`**：提供 `ready` 文档的详细视图，包括其已索引分块和原始文件预览 [examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:58-61]()。
    *   它使用“Chunks”和“Preview”选项卡 [examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:79-87]()。
    *   “Chunks”选项卡分页显示 `KnowledgeChunk` 对象，并处理向量存储不支持分块列表的情况 [examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:120-167]()。
    *   “Preview”选项卡尝试为某些图像和文本类型内联渲染内容，对于其他类型或大文件则回退到下载选项 [examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:35-43]()。
*   **API 客户端**：`knowledgeBaseApi` 处理分页列表、schema 发现以及带进度报告的基于 XHR 的文件上传 [examples/web_ui/frontend/src/api/knowledgeBase.ts:86-153]()。
    *   `uploadDocumentXhr` 函数使用 `XMLHttpRequest` 为文件上传提供字节级进度更新，而 `fetch` API 原生不支持此功能 [examples/web_ui/frontend/src/api/knowledgeBase.ts:86-153]()。
    *   `fetchAllPages` 是一个实用函数，用于将分页 API 端点全部拉取到单个扁平数组中，确保无论页数多少都能检索所有项目 [examples/web_ui/frontend/src/api/knowledgeBase.ts:45-54]()。

来源：[examples/web_ui/frontend/src/components/knowledge/KnowledgeDocumentsPanel.tsx:31-52]()、[examples/web_ui/frontend/src/hooks/useKnowledgeDocuments.ts:16-47]()、[examples/web_ui/frontend/src/api/knowledgeBase.ts:158-220]()、[examples/web_ui/frontend/src/components/knowledge/DocumentDetailDrawer.tsx:1-362]()

---

---

<!-- 10.4 -->
# 10.4 RAGMiddleware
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

---

<!-- 11 -->
# 11 实时语音智能体
本页概述 AgentScope 中的实时语音到语音子系统，涵盖 `src/agentscope/realtime` 与 `src/agentscope/agent/_realtime` [src/agentscope/realtime/__init__.py:1-7]()。该架构支持全双工语音会话、统一事件流、音频传输层适配器以及 `RealtimeAgent` 协调循环 [src/agentscope/realtime/__init__.py:2-6]()。

Title: "Realtime Voice Subsystem Architecture"
```mermaid
graph TD
    subgraph "Natural_Language_Space"
        A["Full-Duplex Voice Session"] --> B["Unified Model Events"]
        A --> C["Audio Transport & VAD"]
    end
    subgraph "Code_Entity_Space"
        D["RealtimeAgent"] --> E["RealtimeModelBase"]
        D --> F["TransportBase"]
        E --> G["OpenAIRealtimeModel, XAIRealtimeModel, GeminiRealtimeModel, DashScopeRealtimeModel"]
        F --> H["LocalAudioTransport"]
    end
```
Sources: `src/agentscope/realtime/__init__.py`, `src/agentscope/realtime/_base.py`

---

## 11.1 RealtimeModelBase 与各提供方实现

`RealtimeModelBase` 定义了基于 WebSocket 的双向语音到语音流式模型的核心抽象约定 [src/agentscope/realtime/_base.py:20-26]()。它负责处理连接生命周期（`connect`/`close`）[src/agentscope/realtime/_base.py:151-174]()、带协议特定转换的 WebSocket 读取循环（`events`）[src/agentscope/realtime/_base.py:176-179]()，以及通过模型卡（`RealtimeModelCard`）进行的模型配置 [src/agentscope/realtime/_base.py:46-70]()。

具体实现包括 `OpenAIRealtimeModel`、`XAIRealtimeModel`、`GeminiRealtimeModel` 和 `DashScopeRealtimeModel` [src/agentscope/realtime/__init__.py:44-50]()，它们各自映射模型卡配置与提供方特定参数。这些模型管理各自的 WebSocket 连接，并将传入的 JSON 消息转换为统一的 `ModelEvent` 流 [src/agentscope/realtime/__init__.py:63-75]()。模型卡（例如 `qwen3.5-omni-flash-realtime.yaml` [src/agentscope/realtime/_dashscope/_models/qwen3.5-omni-flash-realtime.yaml:1]()）定义了诸如 `supports_tools` 和 `input_sample_rate` 等模型能力 [src/agentscope/realtime/_dashscope/_models/qwen3.5-omni-flash-realtime.yaml:1]()。

有关详细信息，请参阅 [RealtimeModelBase 与各提供方实现](#11.1)。

Sources: `src/agentscope/realtime/__init__.py`, `src/agentscope/realtime/_base.py`, `src/agentscope/realtime/_dashscope/_models/qwen3.5-omni-flash-realtime.yaml`

---

## 11.2 实时事件、传输层与 RealtimeAgent

实时子系统将传入的协议事件规范化为统一的 `ModelEvent` 子类（例如 `AudioDeltaEvent`、`TranscriptDeltaEvent`、`ToolCallEvent`、`ResponseDoneEvent` 和 `SpeechStartedEvent`）[src/agentscope/realtime/__init__.py:13-26]()。语音活动检测（`VADBase`）[src/agentscope/realtime/__init__.py:39]() 与音频传输层（`TransportBase`、`LocalAudioTransport`）[src/agentscope/realtime/__init__.py:31-38]() 负责管理音频流与端点检测。

`RealtimeAgent` [src/agentscope/agent/_realtime/_agent.py:102-131]() 将这些组件整合在一起，为模型会话、传输层连接以及 `reply_stream()` 执行期间临时借用的流分别管理生命周期，同时串联状态与工具执行。`RealtimeAgent` 构造函数接收一个 `RealtimeModelBase`、一个 `TransportBase`，以及可选的 `VADBase` 与 `TurnAggregator` [src/agentscope/agent/_realtime/_agent.py:133-184]()。它处理来自传输层的 `AudioFrame` 与 `ControlFrame` [src/agentscope/realtime/_transport/_base.py:1] FileResource，并发出 `AgentEvent` 实例 [src/agentscope/agent/_realtime/_agent.py:24-45]()。

Title: "Realtime Agent Event Flow"
```mermaid
graph TD
    subgraph "Natural_Language_Space"
        UI1["User Voice Audio"] --> UI2["AudioFrame Input"]
        UI3["Text Command"] --> UI4["ControlFrame TEXT"]
    end

    subgraph "Code_Entity_Space"
        UI2 --> VAD["VADBase"]
        VAD --> MA["RealtimeModelBase.push_audio"]
        UI4 --> MB["RealtimeModelBase.push_text"]
        MA --> EV["RealtimeModelBase.events"]
        MB --> EV
        EV --> TA["TurnAggregator"]
        TA --> AE["AgentEvent Stream"]
        AE --> RS["RealtimeAgent.reply_stream"]
        RS --> TR["TransportBase.send_audio"]
    end
```
Sources: `src/agentscope/realtime/__init__.py`, `src/agentscope/realtime/_base.py`, `src/agentscope/agent/_realtime/_agent.py`, `src/agentscope/realtime/_transport/_base.py`

有关详细信息，请参阅 [实时事件、传输层与 RealtimeAgent](#11.2)。

Sources: `src/agentscope/realtime/__init__.py`, `src/agentscope/realtime/_base.py`

---

---

<!-- 11.1 -->
# 11.1 RealtimeModelBase 与各提供方实现
## 目的与范围

本文档详细说明 AgentScope 2.0 中的实时语音模型架构（`src/agentscope/realtime/__init__.py`）[src/agentscope/realtime/__init__.py:1-7]()，其提供全双工语音到语音能力。内容涵盖由 `RealtimeModelBase` 管理的生命周期 [src/agentscope/realtime/_base.py:33-40]()、WebSocket 异步读取循环与经由 `_parse` 的协议转换、模型卡 YAML 模式、凭据集成（`get_realtime_model_classes`）[src/agentscope/credential/_xai.py:48-53]()，以及针对 OpenAI（`OpenAIRealtimeModel`）[src/agentscope/realtime/_openai/_model.py:20-30]()、xAI（`XAIRealtimeModel`）[src/agentscope/realtime/_xai/_model.py:18-31]()、Gemini（`GeminiRealtimeModel`）[src/agentscope/realtime/_gemini/_model.py:27-45]()、DashScope（`DashScopeRealtimeModel`）[src/agentscope/realtime/_dashscope/_model.py:31-38]() 和 DashScope Audio（`DashScopeAudioRealtimeModel`）[src/agentscope/realtime/_dashscope/_audio_model.py:16-22]() 的具体提供方实现。

Sources: `src/agentscope/realtime/__init__.py:1-7`, `src/agentscope/realtime/_base.py:33-40`, `src/agentscope/credential/_xai.py:48-53`, `src/agentscope/realtime/_openai/_model.py:20-30`, `src/agentscope/realtime/_xai/_model.py:18-31`, `src/agentscope/realtime/_gemini/_model.py:27-45`, `src/agentscope/realtime/_dashscope/_model.py:31-38`, `src/agentscope/realtime/_dashscope/_audio_model.py:16-22`

---

## 1. RealtimeModelBase 生命周期与抽象接口

`RealtimeModelBase` 是 AgentScope 中所有全双工实时模型的抽象基类 [src/agentscope/realtime/_base.py:33-39]()。它统一了连接状态、双向音频/文本流式传输、工具结果提交、轮次提交以及基于 WebSocket 的事件迭代。

### 核心生命周期方法与属性

*   `connect(instructions: str, tools: list[dict] | None = None, **kwargs)`：与提供方建立 WebSocket 连接，并发送初始指令、工具以及提供方特定的会话配置 [src/agentscope/realtime/_base.py:146-164]()。
*   `close()`：取消后台读取任务，并优雅地关闭底层 WebSocket 连接 [src/agentscope/realtime/_base.py:167-168]()。
*   `push_audio(pcm: bytes)`：将原始 PCM16 单声道音频缓冲区推入模型输入流 [src/agentscope/realtime/_base.py:180-182]()。
*   `push_text(text: str)`：发送一个文本用户轮次，并请求模型立即响应 [src/agentscope/realtime/_base.py:184-188]()。
*   `push_tool_result(block: ToolResultBlock)`：将函数执行输出回传给模型会话 [src/agentscope/realtime/_base.py:190-192]()。
*   `commit_turn()`：将当前输入音频缓冲区提交为一个完整的用户轮次（在禁用服务端 VAD 时使用）[src/agentscope/realtime/_base.py:194-196]()。
*   `events()`：一个异步生成器，从内部响应队列中产出统一的 `ModelEvent` 实例 [src/agentscope/realtime/_base.py:171-173]()。

### 截断支持（`TruncationSupport`）

实时适配器使用 `TruncationSupport` 枚举声明其截断能力 [src/agentscope/realtime/_base.py:21-31]()：
*   `TruncationSupport.NONE`：提供方不支持服务端中断校正（例如 `XAIRealtimeModel`）[src/agentscope/realtime/_base.py:25]()。
*   `TruncationSupport.EXPLICIT`：提供方接受显式的截断帧（例如 `OpenAIRealtimeModel`）[src/agentscope/realtime/_base.py:29]()。
*   `TruncationSupport.SERVER`：提供方自行校正；`truncate` 为空操作（例如 `GeminiRealtimeModel`）[src/agentscope/realtime/_base.py:26]()。

Sources: `src/agentscope/realtime/_base.py:1-232`, `src/agentscope/realtime/_base.py:21-31`, `src/agentscope/realtime/_base.py:33-40`, `src/agentscope/realtime/_base.py:146-196`

---

## 2. WebSocket 读取循环与事件转换（`_parse`）

实时模型实现在连接后运行一个持久的后台读取任务（`_reader`）[src/agentscope/realtime/_openai/_model.py:136]()。该任务消费原始 WebSocket 帧，解码 JSON 载荷，并通过内部解析例程将其规范化为统一的 `ModelEvent` 子类。

每个具体的 `RealtimeModelBase` 实现中的 `_read()` 方法负责持续从 WebSocket 接收消息，并将解析后的 `ModelEvent` 对象放入 `asyncio.Queue` [src/agentscope/realtime/_openai/_model.py:136-137]()。随后 `events()` 方法从队列中产出这些事件 [src/agentscope/realtime/_openai/_model.py:149-155]()。`_parse()` 方法（或 `_read()` 中的类似逻辑）对于将提供方特定的 WebSocket 消息转换为标准化的 `agentscope.realtime._events.ModelEvent` 类型至关重要。

### 图：实时 WebSocket 传输与事件规范化

```mermaid
graph TD
    subgraph "Natural Language Space"
        NL_Agent["Real-time Voice Session & Agent"]
    end

    subgraph "Code Entity Space"
        RA["RealtimeAgent"]
        RM["RealtimeModelBase"]
        RM_Impl["OpenAIRealtimeModel / DashScopeRealtimeModel"]
        WS["websockets.connect (_ws)"]
        RT["asyncio.create_task (_reader)"]
        EQ["asyncio.Queue (_queue)"]
        ME["agentscope.realtime._events.ModelEvent"]

        RM -- "Inherits" --> RM_Impl
        RM_Impl -- "Manages" --> WS
        RM_Impl -- "Spawns" --> RT
        RT -- "Reads Frames" --> WS
        RT -- "Calls _parse()" --> EQ
        EQ -- "events()" --> RA
        EQ -- "Contains" --> ME
    end

    NL_Agent --> RA
```
Sources: `src/agentscope/realtime/_xai/_model.py:84-136`, `src/agentscope/realtime/_openai/_model.py:92-155`, `src/agentscope/realtime/_events.py:1-75`

---

## 3. 模型卡与凭据集成

实时模型依赖基于 YAML 的模型卡（`RealtimeModelCard`）与凭据子类来定义能力约束、采样率、token 上限和工厂映射。

### 模型卡 YAML 模式

每个实时模型都有一个关联的 YAML 卡片来定义其规格 [src/agentscope/realtime/_dashscope/_models/qwen3.8-omni-flash-realtime.yaml:1-26]()（`RealtimeModelCard`）：
```yaml
type: realtime_model
name: qwen3.8-omni-flash-realtime
label: Qwen3.8-Omni-Flash Realtime
status: active

input_types:
  - audio/pcm
  - image/jpeg
output_types:
  - audio/pcm
  - text/plain

input_sample_rate: 16000
output_sample_rate: 24000

supports_tools: true

max_context_tokens: 196608
max_audio_turns: 100
max_audio_duration_s: 600
max_session_duration_s: 7200
```
`RealtimeModelBase._find_card` 方法负责根据模型名称定位相应的 `RealtimeModelCard` [src/agentscope/realtime/_base.py:90-99]()。`list_models` 类方法则发现给定适配器所支持的全部模型卡 [src/agentscope/realtime/_base.py:101-125]()。

### 凭据注册

凭据充当工厂，通过 `get_realtime_model_classes()` 将提供方配置与具体的 `RealtimeModelBase` 实现关联起来 [src/agentscope/credential/_xai.py:48-53]()。

### 图：凭据与模型卡解析

```mermaid
graph TD
    subgraph "Natural Language Space"
        N1["API Keys & Provider Selection"]
    end
    subgraph "Code Entity Space"
        C1["CredentialBase"]
        C_OpenAI["OpenAICredential"]
        C_XAI["XAICredential"]
        C_Gemini["GeminiCredential"]
        C_DashScope["DashScopeCredential"]

        C1 -- "Inherits" --> C_OpenAI
        C1 -- "Inherits" --> C_XAI
        C1 -- "Inherits" --> C_Gemini
        C1 -- "Inherits" --> C_DashScope

        C_OpenAI -- "get_realtime_model_classes()" --> M_OpenAI["OpenAIRealtimeModel"]
        C_XAI -- "get_realtime_model_classes()" --> M_XAI["XAIRealtimeModel"]
        C_Gemini -- "get_realtime_model_classes()" --> M_Gemini["GeminiRealtimeModel"]
        C_DashScope -- "get_realtime_model_classes()" --> M_DashScope["DashScopeRealtimeModel"]
        C_DashScope -- "get_realtime_model_classes()" --> M_DashScopeAudio["DashScopeAudioRealtimeModel"]

        RC["RealtimeModelCard"]
        RC -- "Defines properties for" --> M_OpenAI
        RC -- "Defines properties for" --> M_XAI
        RC -- "Defines properties for" --> M_Gemini
        RC -- "Defines properties for" --> M_DashScope
        RC -- "Defines properties for" --> M_DashScopeAudio
    end

    N1 --> C_OpenAI
    N1 --> C_XAI
    N1 --> C_Gemini
    N1 --> C_DashScope
```
Sources: `src/agentscope/realtime/_model_card.py:1-50`, `src/agentscope/credential/_xai.py:48-53`, `src/agentscope/realtime/_dashscope/_models/qwen3.8-omni-flash-realtime.yaml:1-26`, `src/agentscope/realtime/_base.py:90-125`

---

## 4. 提供方实现

### 4.1 OpenAI 实时模型（`OpenAIRealtimeModel`）

`OpenAIRealtimeModel` 通过 OpenAI Realtime WebSocket 协议（`/v1/realtime`）通信 [src/agentscope/realtime/_openai/_model.py:20-30]()。
*   **参数**：可通过 `OpenAIRealtimeModel.Parameters` 配置，包括 `voice`（`alloy`、`marin` 等）、`turn_detection`（`server_vad`、`semantic_vad`、`none`）、VAD 阈值以及 `input_audio_transcription` 模型 [src/agentscope/realtime/_openai/_model.py:28-62]()。
*   **音频格式**：PCM 24 kHz 单声道输入与输出 [src/agentscope/realtime/_openai/_model.py:21-26]()。
*   **截断**：支持显式中断管理（`TruncationSupport.EXPLICIT`）[src/agentscope/realtime/_base.py:29]()。
*   **连接**：建立 WebSocket 连接，并发送包含指令与工具定义的 `session.update` 消息 [src/agentscope/realtime/_openai/_model.py:102-137]()。

Sources: `src/agentscope/realtime/_openai/_model.py:20-191`, `tests/realtime_openai_test.py:23-180`

### 4.2 xAI 实时模型（`XAIRealtimeModel`）

`XAIRealtimeModel` 通过 WebSocket（`/v1/realtime`）实现 Grok 语音到语音 API [src/agentscope/realtime/_xai/_model.py:18-31]()。
*   **参数**：包括 `voice`（例如 `"eve"`）、`turn_detection`、`vad_threshold`、`reasoning_effort` 和 `language_hint` [src/agentscope/realtime/_xai/_model.py:29-54]()。
*   **协议差异**：使用嵌套的 `session.audio` 块、正式可用（GA）的响应侧帧（`response.output_audio.delta`），以及以 `response_id` 为键的响应聚合 [src/agentscope/realtime/_xai/_model.py:20-27]()。
*   **截断**：声明 `TruncationSupport.NONE` [src/agentscope/realtime/_base.py:25]()。
*   **连接**：连接到 `wss://{credential.api_host}/v1/realtime` 并发送会话更新消息 [src/agentscope/realtime/_xai/_model.py:114-122]()。

Sources: `src/agentscope/realtime/_xai/_model.py:18-188`

### 4.3 Gemini 实时模型（`GeminiRealtimeModel`）

`GeminiRealtimeModel` 通过 WebSocket（`BidiGenerateContent`）集成 Google 的 Gemini Live 双向音频协议 [src/agentscope/realtime/_gemini/_model.py:27-45]()。
*   **音频格式**：输入采样率 16 kHz，输出采样率 24 kHz [tests/realtime_gemini_test.py:108-116]()。
*   **初始化配置**：发送 `setup` 载荷，其中包含生成配置、预置语音配置（例如 `"Puck"` 或 `"Kore"`）、自动活动检测参数以及工具声明 [tests/realtime_gemini_test.py:121-173]()。
*   **截断**：声明 `TruncationSupport.SERVER` [src/agentscope/realtime/_base.py:26]()。
*   **连接**：连接到 `wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent` 并发送 `setup` 消息 [src/agentscope/realtime/_gemini/_model.py:136-147]()。在接受后续输入之前，它会等待服务端确认 [src/agentscope/realtime/_gemini/_model.py:148-150]()。

Sources: `src/agentscope/realtime/_gemini/_model.py:1-489`, `tests/realtime_gemini_test.py:1-191`

### 4.4 DashScope 实时模型（`DashScopeRealtimeModel` 与 `DashScopeAudioRealtimeModel`）

`DashScopeRealtimeModel` 与 `DashScopeAudioRealtimeModel` 通过 WebSocket（`/api-ws/v1/realtime`）提供与阿里巴巴 Qwen-Omni 及 Qwen-Audio 实时语音 API 的集成 [src/agentscope/realtime/_dashscope/_model.py:31-38]()，[src/agentscope/realtime/_dashscope/_audio_model.py:16-22]()。
*   **参数**：可通过 `Parameters` 配置，包括 `voice`（例如 `"Cherry"` 或 `"longanqian"`）、`turn_detection`、VAD 阈值以及 `input_audio_transcription` [src/agentscope/realtime/_dashscope/_model.py:40-55]()，[src/agentscope/realtime/_dashscope/_audio_model.py:24-41]()。
*   **能力**：全双工 WebSocket 通信，支持 16 kHz 音频输入、24 kHz 输出、工具调用以及会话配置更新（`session.update`）[src/agentscope/realtime/_dashscope/_model.py:136-146]()。
*   **文本输入**：`DashScopeRealtimeModel` 支持音频/图像输入，而 `DashScopeAudioRealtimeModel` 支持文本输入（`supports_text_input = True`）[src/agentscope/realtime/_dashscope/_audio_model.py:43]() 和历史重放（`replay_history`）[src/agentscope/realtime/_dashscope/_audio_model.py:44]()。
*   **连接**：连接到由 `credential.base_url` 推导出的 DashScope 实时 WebSocket 端点，并发送会话初始化数据 [src/agentscope/realtime/_dashscope/_model.py:22-28]()，[src/agentscope/realtime/_dashscope/_model.py:121-136]()。

Sources: `src/agentscope/realtime/_dashscope/_model.py:1-445`, `src/agentscope/realtime/_dashscope/_audio_model.py:1-251`, `tests/realtime_dashscope_test.py:1-206`

---

---

<!-- 11.2 -->
# 11.2 实时事件、传输层与 RealtimeAgent
本 wiki 页面介绍 AgentScope 中的实时语音到语音子系统，重点包括事件类型定义（`ModelEvent`）、语音活动检测（VAD）与轮次检测机制、用于打断（barge-in）处理的截断支持、音频传输层抽象（`TransportBase` 与 `LocalAudioTransport`），以及将模型会话、状态和工具串联为双向语音循环的 `RealtimeAgent` 类 [src/agentscope/agent/_realtime/_agent.py:102-131]()，[tests/realtime_agent_test.py:29-40]()。

Sources: [src/agentscope/agent/_realtime/_agent.py:102-131](), [tests/realtime_agent_test.py:29-40]()

---

## 1. 实时模型事件（`ModelEvent`）

实时模型集成会从 WebSocket 连接流式传输异步事件。这些事件被解析为实时事件模块中定义的 `ModelEvent` 类型化子类 [src/agentscope/agent/_realtime/_agent.py:10-10]()，[tests/realtime_agent_test.py:59-59]()。关键事件类型包括：

*   `AudioDeltaEvent`：承载来自模型的增量 PCM 音频块（`pcm`）和采样率元数据 [tests/realtime_agent_test.py:103-103]()
*   `TranscriptDeltaEvent`：承载助手语音的增量文本转录片段 [tests/realtime_agent_test.py:102-102]()
*   `ResponseDoneEvent`：表示模型响应轮次完成，包含 token 用量计数 [tests/realtime_agent_test.py:111-111]()
*   `SpeechStartedEvent` / `SpeechEndedEvent`：表示用户或模型语音的 VAD 状态转换 [tests/realtime_agent_test.py:88-88]()
*   `InputTranscriptionEvent`：包含用户音频输入的转写文本 [tests/realtime_agent_test.py:89-89]()
*   `ResponseCreatedEvent`：表示模型已开始生成响应 [tests/realtime_agent_test.py:90-90]()
*   `SessionEndedEvent`：表示模型会话已结束 [tests/realtime_agent_test.py:188-193]()

这些事件在 `RealtimeAgent.reply_stream()` 异步生成器内被消费，用于更新内部跟踪状态，并向后续消费者发出相应的 `AgentEvent` 对象 [src/agentscope/agent/_realtime/_agent.py:102-131]()，[tests/realtime_agent_test.py:182-190]()。

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL_EV["ModelWebSocketStream"] --> NL_PARSE["EventParsingAndTranslation"]
    end

    subgraph "CodeEntitySpace"
        WS["RealtimeModelBase.events"] --> EV["ModelEventSubclasses"]
        EV --> ADE["AudioDeltaEvent"]
        EV --> TDE["TranscriptDeltaEvent"]
        EV --> RDE["ResponseDoneEvent"]
        EV --> RCE["ResponseCreatedEvent"]
        EV --> SEE["SessionEndedEvent"]
        EV --> STE["SpeechStartedEvent"]
        EV --> SEE2["SpeechEndedEvent"]
        EV --> ITE["InputTranscriptionEvent"]
        EV --> AGENT["RealtimeAgent.reply_stream"]
    end

    classDef default font-family:monospace;
    class WS,EV,ADE,TDE,RDE,RCE,SEE,STE,SEE2,ITE,AGENT default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:102-131](), [tests/realtime_agent_test.py:88-112]()

---

## 2. VAD 与轮次检测

语音活动检测（VAD）决定用户语音边界如何判定。AgentScope 既支持提供方原生的轮次检测，也支持通过 `VADBase` 由调用方管理的 VAD [src/agentscope/agent/_realtime/_agent.py:162-170]()，[tests/realtime_agent_test.py:39-40]()。

*   `VADBase` 与 `SpeechTransition`：当向 `RealtimeAgent` 提供自定义 VAD 引擎时，提供方侧的轮次检测将被禁用（`turn_detection_disabled=True`），以确保轮次边界只有一个事实来源 [src/agentscope/agent/_realtime/_agent.py:162-170]()，[tests/realtime_agent_test.py:171-174]()
*   **打断（barge-in）处理**：当用户抢话打断模型时，`STARTED` 语音转换会中止当前正在播放的助手回复 [src/agentscope/agent/_realtime/_agent.py:165-167]()
*   **轮次完成**：`ENDED` 语音转换会结束用户的音频轮次，提交缓冲区，并请求模型响应 [src/agentscope/agent/_realtime/_agent.py:167-170]()

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL_VAD["UserVoiceActivity"] --> NL_TRANS["SpeechStateTransitions"]
    end

    subgraph "CodeEntitySpace"
        AF["AudioFrame"] --> VAD["VADBase.on_audio_frame"]
        VAD --> ST["SpeechTransition"]
        ST -- "SpeechTransition.STARTED" --> CR["RealtimeAgent.cancel_response"]
        ST -- "SpeechTransition.ENDED" --> CT["RealtimeAgent.commit_turn"]
        CT --> RR["RealtimeAgent.request_response"]
    end

    classDef default font-family:monospace;
    class AF,VAD,ST,CR,CT,RR default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:162-170](), [tests/realtime_agent_test.py:39-40]()

---

## 3. 截断支持与中断管理

当用户打断正在进行的助手轮次（barge-in）时，系统必须协调实际播放给用户的音频与模型生成的音频之间的差异。这通过截断配置和 `_Reply` 对齐辅助类来管理 [src/agentscope/agent/_realtime/_agent.py:69-83]()，[tests/realtime_agent_test.py:30-34]()。

*   `_Reply`：跟踪进行中的助手响应项，维护音频时长（毫秒）与转录长度之间的对齐标记 [src/agentscope/agent/_realtime/_agent.py:69-83]()。
*   中断处理会计算与中断前已向用户播放的音频时长精确匹配的转录前缀 [src/agentscope/agent/_realtime/_agent.py:69-83]()。

```mermaid
graph TD
    UI["UserInterruptEvent"] --> CA["RealtimeAgent.clear_audio"]
    CA --> PP["PlayoutPosition"]
    PP --> SP["_Reply.spoken_prefix"]
    SP --> TR["RealtimeModelBase.truncate"]

    classDef default font-family:monospace;
    class UI,CA,PP,SP,TR default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:69-83](), [tests/realtime_agent_test.py:30-34]()

---

## 4. 传输层（`TransportBase` 与 `LocalAudioTransport`）

传输层将输入/输出通道（例如本地麦克风/扬声器，或浏览器 WebRTC/WebSocket 连接）与 `RealtimeAgent` 逻辑解耦 [src/agentscope/agent/_realtime/_agent.py:102-121]()，[tests/realtime_agent_test.py:38-38]()。

*   `TransportBase`：抽象基类，定义用于流式传输传入音频与控制帧的接口方法 [tests/realtime_agent_test.py:38-38]()。
*   `AudioFrame`：传入 PCM 音频块的数据容器 [tests/realtime_agent_test.py:30-30]()。
*   `ControlFrame`：承载控制指令（例如 UI 中断、用户键入轮次）[tests/realtime_agent_test.py:31-32]()。
*   `PlayoutPosition`：跟踪播放时间戳，以协调打断清理 [tests/realtime_agent_test.py:34-34]()。
*   `LocalAudioTransport`：实现声卡输入与输出循环，用于本地测试和终端运行 [tests/realtime_agent_test.py:3-3]()。

```mermaid
graph TD
    TB["TransportBase"] --> LAT["LocalAudioTransport"]
    LAT --> INC["incoming() -> AsyncIterator[TransportFrame]"]
    LAT --> SA["send_audio(pcm, item_id)"]
    LAT --> CA["clear_audio() -> PlayoutPosition"]

    classDef default font-family:monospace;
    class TB,LAT,INC,SA,CA default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:102-121](), [tests/realtime_agent_test.py:29-40]()

---

## 5. `RealtimeAgent` 与语音循环串联

`RealtimeAgent` 类通过将模型会话生命周期与各传输层连接解耦，来编排双向语音对话 [src/agentscope/agent/_realtime/_agent.py:102-121]()。

### 会话分离与生命周期
三种不同的生命周期被有意分开 [src/agentscope/agent/_realtime/_agent.py:102-121]()：
1.  **智能体与模型会话**：通过 `async with agent:` 打开，并在多个客户端连接和传输层重连期间保持活跃 [src/agentscope/agent/_realtime/_agent.py:102-121]()。模型会话可能在长时间静默期间超时，并在下一次说话时重新建立，而无需触碰传输层 [src/agentscope/agent/_realtime/_agent.py:102-121]()。
2.  **传输层连接**：由调用方拥有；可以断开并重连，而不会丢失模型会话状态 [src/agentscope/agent/_realtime/_agent.py:102-121]()。
3.  **`reply_stream()`**：为活跃的流式执行同时借用智能体会话和传输层 [src/agentscope/agent/_realtime/_agent.py:102-121]()。

### 工具包与状态集成
`RealtimeAgent` 接受可选的 `Toolkit` 和 `AgentState` [src/agentscope/agent/_realtime/_agent.py:133-181]()。当模型触发工具调用事件时，智能体在本地执行该工具，通过 `state.permission_context` 评估权限，并将得到的 `ToolResultBlock` 推送回模型 [src/agentscope/agent/_realtime/_agent.py:133-181]()，[tests/realtime_agent_test.py:205-208]()。

```mermaid
graph TD
    RA["RealtimeAgent"] --> MOD["RealtimeModelBase"]
    RA --> TK["Toolkit"]
    RA --> ST["AgentState"]
    RA --> TR["TransportBase"]
    RA --> RS["reply_stream"]
    RS --> EV["AgentEvent stream"]

    classDef default font-family:monospace;
    class RA,MOD,TK,ST,TR,RS,EV default;
```
Sources: [src/agentscope/agent/_realtime/_agent.py:102-181](), [tests/realtime_agent_test.py:205-208]()

---

---

<!-- 12 -->
# 12 术语表
## 目的与范围

本 wiki 页面定义 AgentScope 2.0 中使用的代码库特定术语、行话、缩写和领域概念。它为 ReAct 循环、消息协议、工具包、工作区环境和实时语音子系统等核心组件提供技术定义、架构背景和代码位置指引。

---

## 1. 核心抽象与工具系统

### Msg 与内容块
`Msg` 是 AgentScope 中智能体之间数据交换的基本单元，封装了发送者身份、角色以及一组结构化内容块序列 [src/agentscope/message/_base.py:70-118]()。内容块表示消息中的类型化载荷，包括 `TextBlock`、`ThinkingBlock`、`ToolCallBlock`、`ToolResultBlock`、`DataBlock`（用于通过 `Base64Source` 或 `URLSource` 承载多模态媒体）以及 `HintBlock` [src/agentscope/message/_base.py:9-22]()。

**自然语言到代码实体的映射：消息与块协议**

```mermaid
graph TD
    subgraph "NaturalLanguageSpace"
        NL1["User question / text"]
        NL2["Model reasoning process"]
        NL3["Tool execution invocation"]
        NL4["Multimodal image/audio data"]
    end

    subgraph "CodeEntitySpace"
        TB["TextBlock(type='text')"]
        ThB["ThinkingBlock(type='thinking')"]
        TCB["ToolCallBlock(type='tool_call')"]
        DB["DataBlock(type='data')"]
    end

    NL1 --> TB
    NL2 --> ThB
    NL3 --> TCB
    NL4 --> DB

    TB --> Msg["Msg(role='user'|'assistant', content=[...])"]
    ThB --> Msg
    TCB --> Msg
    DB --> Msg
```
Sources: [src/agentscope/message/_base.py:70-118](), [src/agentscope/message/_base.py:9-22]()

### AgentEvent
智能体执行期间发出的异步流式事件（例如 `ReplyStartEvent`、`TextBlockDeltaEvent`、`ToolCallStartEvent`、`RequireUserConfirmEvent` 等），使 UI 和消费者能够跟踪细粒度的生命周期步骤 [src/agentscope/agent/_agent.py:36-66]()。

Sources: [src/agentscope/agent/_agent.py:36-66]()

### 工具包与 ToolGroup
`Toolkit` 是中央编排器，负责注册、校验并执行工具函数、MCP 客户端和 skill [src/agentscope/tool/_toolkit.py:88-115]()。`ToolGroup` 允许将工具组织为逻辑集合，并可在工具上下文中动态激活或停用 [src/agentscope/state/_state.py:32-45]()。

Sources: [src/agentscope/tool/_toolkit.py:88-115](), [src/agentscope/state/_state.py:32-45]()

### MCP（Model Context Protocol）
一种开放协议，使智能体能够通过支持 stdio 或 HTTP 传输层的 `MCPClient` 实例安全地连接外部工具、资源和数据源 [src/agentscope/mcp/_mcp_client.py:1-10]()。

Sources: [src/agentscope/mcp/_mcp_client.py:1-10]()

### Skill
封装好的领域知识包或提示词（例如 `agentscope-skill` 或自定义 markdown 指令），智能体可以动态发现并加载到其工作区或执行上下文中 [README.md:81]()。Skill 通过 `SkillLoaderBase` 加载 [src/agentscope/skill/_local_loader.py:10-11]()，并可使用 `SkillViewer` 工具查看 [src/agentscope/tool/_toolkit.py:166-169]()。

Sources: [README.md:81](), [src/agentscope/skill/_local_loader.py:10-11](), [src/agentscope/tool/_toolkit.py:166-169]()

### 分类器
`agentscope.classifier` 包及 `JevClassifierModel` 等模型，为智能体决策工作流提供结构化的意图与问题分类（例如 `BinaryQuestion`、`ChoiceQuestion`、`ScoreQuestion`）[README.md:81]()。

Sources: [README.md:81]()

---

## 2. 智能体执行与编排

### ReAct（Reason-Act）循环
`Agent` 类的核心执行范式：模型在生成推理/思考块或工具调用（`Acting`）、执行工具、处理结果之间交替，直到形成最终回复 [src/agentscope/agent/_agent.py:117-170]()。`ReActConfig` 控制最大迭代次数和执行超时等参数 [src/agentscope/agent/_config.py:409-442]()。

Sources: [src/agentscope/agent/_agent.py:117-170](), [src/agentscope/agent/_config.py:409-442]()

### PermissionMode 与 PermissionEngine
`PermissionEngine` 根据当前权限上下文和规则集评估工具执行请求，支持只读限制或要求用户确认（`PermissionBehavior.ASK`）等模式 [src/agentscope/agent/_agent.py:192-194]()。`PermissionMode` 是定义这些治理行为的枚举 [src/agentscope/permission/_base.py:10-20]()。

Sources: [src/agentscope/agent/_agent.py:192-194](), [src/agentscope/permission/_base.py:10-20]()

### GoalPipeline 与 SOP
更高层的编排结构。`GoalPipeline` 沿固定工作流执行多智能体序列，而标准作业流程（SOP）子系统则定义结构化的多智能体协作模式 [README.md:77](), [README_zh.md:75]()。

Sources: [README.md:77](), [README_zh.md:75]()

### A2A（Agent-to-Agent）
一种协议与互操作层（`A2AAgent`），使本地智能体能够与远程的 A2A 兼容智能体实例对话并委派任务 [README.md:85]()。

**自然语言到代码实体的映射：智能体执行与治理**

```mermaid
graph LR
    subgraph "NaturalLanguageSpace"
        Intent["Execute task with tool"]
        PermCheck["Ask user permission"]
        Workflow["Run multi-agent pipeline"]
    end

    subgraph "CodeEntitySpace"
        ReAct["Agent.reply_stream() (src/agentscope/agent/_agent.py)"]
        PE["PermissionEngine (src/agentscope/agent/_agent.py)"]
        GP["GoalPipeline / SOP Subsystem"]
    end

    Intent --> ReAct
    PermCheck --> PE
    Workflow --> GP
```
Sources: [src/agentscope/agent/_agent.py:117-194](), [src/agentscope/agent/_config.py:409-442](), [src/agentscope/permission/_base.py:10-20](), [README.md:77](), [README.md:85](), [README_zh.md:75]()

---

## 3. 工作区、环境与基础设施

### 工作区与 IsolationPolicy
`WorkspaceBase` 及其具体实现（例如 `LocalWorkspace`，或 Docker、E2B、K8s、Daytona、OpenSandbox、Bubblewrap 和 AppleContainer 等容器化后端）提供沙箱化文件系统与工具执行环境 [src/agentscope/workspace/_base.py:10-20]()。`IsolationPolicy` 定义工作区如何按租户、会话或智能体划分作用域 [src/agentscope/workspace/_manager.py:10-20]()。

Sources: [src/agentscope/workspace/_base.py:10-20](), [src/agentscope/workspace/_manager.py:10-20]()

### MessageBus
一种应用层消息基础设施，提供分布式会话锁定、事件发布/订阅以及收件箱消息投递。实现包括 Redis 存储后端 [src/agentscope/server/storage/_redis_storage.py:10-20]()。

Sources: [src/agentscope/server/storage/_redis_storage.py:10-20]()

### Hub 与 Channel
- **Hub**：资源仓库，例如 `GitHubMCPHub` 和 `ClawHub`，允许用户浏览并将 MCP 工具和 skill 安装到应用中 [docs/NEWS_zh.md:20-21]()。
- **Channel**：集成网关，将智能体服务会话连接到外部即时通讯平台（钉钉、飞书、Discord）[docs/NEWS_zh.md:16-18]()。

Sources: [docs/NEWS_zh.md:16-18](), [docs/NEWS_zh.md:20-21]()

### ChatUsage
一种数据结构，用于跟踪各次聊天模型调用中的 token 消耗指标（提示 token、补全 token、缓存读取 token、缓存创建 token）[src/agentscope/model/_base.py:10-20]()。

Sources: [src/agentscope/model/_base.py:10-20]()

---

## 4. 实时、语音与可观测性

### VAD（语音活动检测）
语音到语音流水线中的一种机制，用于检测用户语音开始/结束边界，从而控制对话轮次切换。这是 `RealtimeAgent` 中的关键组件 [README.md:84]()。

Sources: [README.md:84]()

### 实时 ModelEvent
实时多模态语音模型特有的流式事件类型（例如音频增量事件、转录更新和中断信号），由 `RealtimeAgent` 处理 [README.md:83]()。这些事件是实时智能体统一事件模型的一部分。

Sources: [README.md:83]()

---

## 5. 缩写表

| 缩写 | 全称 | 描述 | 代码位置 |
| :--- | :--- | :--- | :--- |
| **MCP** | Model Context Protocol | 用于将 LLM 连接到外部工具和数据源的标准协议。 | [src/agentscope/mcp/_mcp_client.py:1-10]() |
| **OTEL** | OpenTelemetry | 用于分布式追踪和指标收集的可观测性框架。 | [src/agentscope/opentelemetry/_trace.py:1-10]() |
| **TTS** | Text-to-Speech | 将文本输出转换为音频块或音频流的子系统。 | [src/agentscope/models/tts/_base.py:1-10]() |
| **RAG** | Retrieval-Augmented Generation | 使用检索到的知识库文档为智能体响应提供依据的框架。 | [src/agentscope/rag/_base.py:1-10]() |
| **SSE** | Server-Sent Events | 用于将智能体事件推送到 Web UI 的 HTTP 流式协议。 | [src/agentscope/server/protocol.py:1-10]() |
| **HITL** | Human-in-the-Loop | 暂停执行以等待用户确认或干预的治理机制。 | [src/agentscope/agent/_agent.py:55-58]() |
| **VAD** | Voice Activity Detection | 用于在实时语音会话中检测语音片段的音频处理技术。 | [README.md:84]() |
| **SOP** | Standard Operating Procedure | 用于多智能体协调的结构化工作流定义。 | [README.md:77]() |
| **A2A** | Agent-to-Agent | 允许智能体与远程对等智能体通信的协议。 | [README.md:85]() |

Sources: [src/agentscope/mcp/_mcp_client.py:1-10](), [src/agentscope/opentelemetry/_trace.py:1-10](), [src/agentscope/models/tts/_base.py:1-10](), [src/agentscope/rag/_base.py:1-10](), [src/agentscope/server/protocol.py:1-10](), [src/agentscope/agent/_agent.py:55-58](), [README.md:77](), [README.md:84](), [README.md:85]()

---
