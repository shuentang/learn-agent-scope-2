# 模块 2：Toolkit

## 学习目的

本课验证 AgentScope 如何通过同一个 `Toolkit` 管理三类能力：

- Python Tool：`normalize_vin()` 把 17 位 VIN 统一为大写。
- MCP Tool：`mcp_server.py` 以 stdio 启动独立进程，提供故障码、配件和订单查询。
- Skill：`skills/*/SKILL.md` 保存不同业务场景的操作规则，由内置 `Skill` Tool 按需读取。

完成本课后，应能解释模型调用工具的完整路径：

```text
UserMsg
  -> Agent.reply_stream()
  -> Toolkit.get_tool_schemas()
  -> 模型产生 ToolCallBlock
  -> PermissionEngine 检查
  -> Toolkit.call_tool()
  -> FunctionTool / MCPTool / SkillViewer
  -> ToolResponse
  -> 模型根据 ToolResultBlock 生成最终 Msg
```

本课中的 MCP 服务进程与主程序分离，模拟远程服务的协议边界；传输方式使用本机 stdio。`build_http_mcp_client()` 演示了远程 Streamable HTTP MCP 的配置方式，但没有连接外部服务。

## 目录说明

```text
lesson_02_toolkit/
├── lesson.py                 # 命令行入口
├── mcp_server.py             # 独立 stdio MCP 服务
├── lesson_app/
│   ├── config.py             # 根目录 .env 的 DeepSeek 配置读取
│   ├── model_factory.py      # DeepSeekChatModel + Agent 构造
│   └── service.py            # Toolkit 装配、调用与流事件收集
├── skills/                   # 三个场景的 Skill 文档
└── test_lesson.py            # 离线正常、异常、并发测试
```

## 学习方法

按以下顺序阅读和运行：

1. 阅读 `lesson_app/service.py::open_demo_toolkit()`，确认 Python Tool、`MCPClient` 和 `LocalSkillLoader` 如何注册到同一个 `Toolkit`。
2. 阅读 `mcp_server.py`，确认 MCP Tool 的函数定义及 `ToolAnnotations(readOnlyHint=True)`。只读标记使查询类 Tool 能通过默认权限检查。
3. 阅读 `skills/automotive-diagnosis/SKILL.md`，理解 Skill 只提供规则和说明，不直接执行 Python 或 MCP 函数。
4. 先执行离线模式，观察 `Toolkit.call_tool()` 直接调用 Skill 和 MCP Tool 的结果。
5. 再执行 DeepSeek 模式，观察真实模型在 `reply_stream()` 中先调用 `Skill`，再调用匹配的 MCP Tool。
6. 阅读 `test_lesson.py`，将正常、异常和并发测试与实现对应起来。

重点观察 `SCENARIOS`。它给每个场景定义 Skill、允许调用的 MCP Tool 和入参名，避免业务层按模型文本随意选择 Tool。

## 运行前准备

从 `agentscope/` 目录运行，使用项目虚拟环境：

```powershell
cd C:\Users\Administrator\Desktop\L05_agentscope-learning\agentscope
```

真实模型模式需要项目根目录 `.env` 包含以下配置，密钥不能提交到 Git：

```dotenv
LLM_URL=...
LLM_API_KEY=...
LLM_MODEL=...
LLM_TIMEOUT_SECONDS=...
AGENT_MAX_LOOP=...
```

## 如何运行

### 1. 离线模式

离线模式不请求 LLM。它会依次执行诊断、配件、售后场景，验证 stdio MCP discovery、Skill 读取和 `Toolkit.call_tool()`。

```powershell
.\.venv\Scripts\python.exe ..\basic_lessons\lesson_02_toolkit\lesson.py --mode offline
```

### 2. DeepSeek 模式

默认模式为 `deepseek`。下面的请求会触发故障诊断 Skill 和 `query_dtc` MCP Tool：

```powershell
.\.venv\Scripts\python.exe ..\basic_lessons\lesson_02_toolkit\lesson.py --mode deepseek
```

可以替换问题，观察不同调用路径：

```powershell
.\.venv\Scripts\python.exe ..\basic_lessons\lesson_02_toolkit\lesson.py --question "查询订单 A10086"
.\.venv\Scripts\python.exe ..\basic_lessons\lesson_02_toolkit\lesson.py --question "请帮我标准化 VIN 1HGCM82633A004352"
```

输出包含：

- `Tool 调用顺序`：验证模型是否先读取 Skill，再调用对应 Tool。
- `事件类型`：包含 `ReplyStartEvent`、模型调用、Tool 调用/结果、文本输出和 `ReplyEndEvent`。
- `回答`：最终 `Msg` 的文本内容。

### 3. 离线测试

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s ..\basic_lessons\lesson_02_toolkit -p test_lesson.py -q
```

测试覆盖：

- 正常：Python Tool、MCP Tool、Skill schema 和三类业务场景。
- 异常：未知 Tool 返回 `ToolResponse(state="error")`，未知场景抛出 `ValueError`。
- 并发：诊断和售后请求同时执行，结果不会串值。
- 配置：HTTP MCP Client 只验证构造参数，不访问网络。

## 重点与边界

1. `Toolkit` 提供统一 schema 与调用入口，Tool 的来源可以不同。
2. Skill 不等于 Tool 实现。Skill 是模型执行前可读取的规则文本；实际查询由 Python Tool 或 MCP Tool 完成。
3. MCP Tool 名称有客户端前缀，例如 `mcp__vehicle_service__query_dtc`。该名称来自 `MCPClient.name` 和服务端 Tool 名称。
4. `MCPClient.connect()`、`close()` 负责 stdio 服务的连接和子进程生命周期。任何异常路径都应关闭客户端。
5. 真实模型结果受模型和提示词影响。课程使用 `SCENARIOS` 验证确定性业务映射；使用 DeepSeek 模式验证模型侧 Tool selection。

## 源码与验证依据

- `agentscope/src/agentscope/tool/_toolkit.py::Toolkit.get_tool_schemas`、`Toolkit.call_tool`
- `agentscope/src/agentscope/mcp/_mcp_client.py::MCPClient.connect`、`list_tools`、`close`
- `agentscope/src/agentscope/skill/_local_loader.py::LocalSkillLoader.list_skills`
- `agentscope/src/agentscope/agent/_agent.py::Agent.reply_stream`
- `test_lesson.py::ToolkitLessonTest`

已在项目虚拟环境中执行离线 `unittest`，5 项通过；并执行过 DeepSeek 实际调用，P0302 请求的 Tool 顺序为 `Skill -> mcp__vehicle_service__query_dtc`。
