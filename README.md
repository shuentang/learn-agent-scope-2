# AgentScope 学习与诊断服务实验

基于当前安装的 AgentScope 源码，按阶段验证核心组件，并逐步交付可运行的诊断 Agent 服务。

主目标（约 90%）：用 AgentScope 交付诊断服务。  
次目标（约 10%）：掌握框架执行机制，具备小范围二次开发能力。

## 项目结构

```text
.
├── AGENTS.md                 # 本仓库 Agent 协作约定
├── basic_lessons/            # 初级 6 课：组件与最小实验
├── high_lessons/             # 高级课：服务化、SSE、Session、RAG、可观测性
├── learning-notes/           # 课程大纲、进度与验收、实施清单
├── embedding_service/        # 本地 BGE-M3 OpenAI-compatible Embedding 服务
├── agentscope-docs/          # AgentScope 文档与 DeepWiki 学习材料
└── agentscope/               # 本地源码/虚拟环境副本（默认不入库）
```

`agentscope/`、`.venv/`、`.env`、运行时目录和缓存默认被忽略，需在本地自行准备。

## 学习进度

### 初级（已完成）

| 课程 | 内容 | 目录 |
|---|---|---|
| 1 | ReAct / Agent / HITL | `basic_lessons/lesson_01_react_agent/` |
| 2 | Toolkit / MCP / Skill | `basic_lessons/lesson_02_toolkit/` |
| 3 | Model / Context / Middleware | `basic_lessons/lesson_03_model_context_middleware/` |
| 4 | RAG 检索注入 | `basic_lessons/lesson_04_memory_rag/` |
| 5 | Mem0 长期记忆 | `basic_lessons/lesson_05_long_term_memory/` |
| 6 | Workspace / Offloader | `basic_lessons/lesson_06_workspace_offloader/` |

### 高级（进行中）

| 阶段 | 工程问题 | 状态 | 目录 |
|---|---|---|---|
| 0 | 服务层装配与请求边界 | 已完成 | `high_lessons/lesson_00_service_boundaries/` |
| 1 | FastAPI + AgentScope + SSE | 已完成 | `high_lessons/lesson_01_fastapi_sse/` |
| 2 | Session 生命周期、并发隔离、持久化 | 已完成 | `high_lessons/lesson_02_session_persistence/` |
| 3 | RAG 服务化补完 | 已完成 | `high_lessons/lesson_03_rag_service/` |
| 4 | OpenTelemetry / Langfuse | 已完成（本地 OTel；Langfuse 未接通） | `high_lessons/lesson_04_observability/` |
| 5 | 认证与 Resource Access Policy | 未开始 | `high_lessons/lesson_05_auth_policy/` |
| 6 | 可靠性、压测、Docker 部署 | 未开始 | `high_lessons/lesson_06_reliability_deploy/` |
| 7 | 收口：最小生产诊断 Agent 服务 | 未开始 | `high_lessons/capstone_diagnostic_service/` |

选修实验位于 `high_lessons/optional_*` 与 `high_lessons/capstone_core_service/`。

详细记录见：

- [learning-notes/初级课程大纲.md](learning-notes/初级课程大纲.md)
- [learning-notes/高级课程大纲.md](learning-notes/高级课程大纲.md)
- [learning-notes/进度与验收.md](learning-notes/进度与验收.md)
- [learning-notes/下一窗口实施清单.md](learning-notes/下一窗口实施清单.md)

## 环境要求

- Python 3.11+（课程验收以 `agentscope/.venv` 的 3.11 为准）
- 可编辑安装的 AgentScope 源码（建议放到本仓库旁的 `agentscope/`，或设置 `PYTHONPATH`）
- 按课程需要准备：DeepSeek / DashScope、Milvus、Redis、本地 Embedding 等

## 快速开始

1. 克隆仓库：

```powershell
git clone https://github.com/shuentang/learn-agent-scope-2.git
cd learn-agent-scope-2
```

2. 准备 AgentScope 运行时（示例）：

```powershell
# 将 AgentScope 源码放到 ./agentscope
# 并创建虚拟环境后安装依赖
cd agentscope
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

3. 配置环境变量：

```powershell
Copy-Item .env.example .env
# 按需填写 LLM / DashScope / Redis / Milvus / Langfuse
```

4. 运行某一课的离线测试（以高级第 1 课为例）：

```powershell
cd agentscope
.\.venv\Scripts\python.exe -m unittest discover -s ../high_lessons/lesson_01_fastapi_sse -p test_lesson.py -q
```

每课的真实模型演示、边界说明和验收标准见对应目录下的 `README.md`。

## 本地 Embedding 服务

`embedding_service/` 提供兼容 OpenAI Embeddings 的本地 BGE-M3 服务，可用于 RAG 实验。详见 [embedding_service/README.md](embedding_service/README.md)。

## 约定

- 输出语言：简体中文，保留英文技术术语。
- 结论必须基于当前安装版本与真实源码，不虚构 API。
- 每个关键行为覆盖正常、异常、并发三类测试。
- 每轮只推进一个有深度的工程问题；不提前接入无关基础设施。
- 协作约定见 [AGENTS.md](AGENTS.md)。

## 仓库说明

本仓库是学习与实验交付物，不是 AgentScope 上游本身。`agentscope/` 源码副本与密钥文件不会推送到 GitHub。
