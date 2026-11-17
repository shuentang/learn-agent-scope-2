# 第 1 课：ReAct / Agent / HITL

## 问题与边界

本课验证 AgentScope `Agent` 的三个执行边界：ReAct 循环中的工具调用、需要人工确认时的停驻与恢复、以及停驻后的中断。使用真实 DeepSeek 模型跑通场景，离线测试用脚本化模型复现同一事件序列。

不接 Memory、Workspace、FastAPI 或持久化 Session；这些能力在后续课程单独验证。

## 当前版本与源码依据

- 运行时：`agentscope/.venv/Scripts/python.exe`，Python 3.11.17，AgentScope `2.0.12dev`。
- `agentscope/src/agentscope/agent/_agent.py::Agent.reply_stream`：以事件流方式执行一次回复，工具调用、确认请求和文本增量都从该流输出。
- `agentscope/src/agentscope/agent/_agent.py::Agent.reply`：恢复被挂起的回复；传入 `UserConfirmResultEvent` 时继续未完成的 Tool 调用，传入 `structured_schema` 时走结构化输出。
- `agentscope/src/agentscope/event/_event.py::RequireUserConfirmEvent`、`UserConfirmResultEvent`、`UserInterruptEvent`：确认、恢复和中断的事件契约。
- `agentscope/src/agentscope/permission/_types.py::PermissionBehavior`：`ASK` 决定 Tool 调用是否停驻等待人工确认。
- `agentscope/src/agentscope/agent/_structured_output_tool.py`：结构化输出通过内置 Tool 完成，不依赖提示词解析。
- 框架测试：`agentscope/tests/hitl_user_confirmation_test.py`、`agent_basic_test.py`、`agent_structured_output_test.py`、`agent_interrupt_test.py`。

## 调用链

```text
UserMsg
  |
  v
Agent.reply_stream()
  |
  +-- 模型返回 ToolCallBlock(confirm_weather)
  |     |
  |     v
  |   Tool.check_permissions() -> ASK
  |     |
  |     v
  |   RequireUserConfirmEvent（回复停驻，Tool 尚未执行）
  |
  +-- UserConfirmResultEvent（确认 / 拒绝）
        |
        v
      Agent.reply()
        |
        +-- confirmed=True  -> 执行 Tool -> ToolResultBlock(SUCCESS) -> 最终 Msg
        +-- confirmed=False -> ToolResultBlock(DENIED) -> 模型继续回复
```

结构化输出走 `Agent.reply(..., structured_schema=WeatherReport)`；中断走 `Agent.reply_stream(UserInterruptEvent(...))`，用于结束已停驻但不再等待确认的回复。

## 运行

从 `agentscope/` 执行：

```powershell
.venv/Scripts/python.exe -m unittest discover -s ../basic_lessons/lesson_01_react_agent -p test_lesson.py -q
.venv/Scripts/python.exe ../basic_lessons/lesson_01_react_agent/lesson.py --scenario react
.venv/Scripts/python.exe ../basic_lessons/lesson_01_react_agent/lesson.py --scenario all
```

`--scenario` 可选 `react`、`structured`、`interrupt`、`all`；真实模型场景读取根目录 `.env` 中的 `LLM_URL`、`LLM_API_KEY`、`LLM_MODEL`、`LLM_TIMEOUT_SECONDS`、`AGENT_MAX_LOOP`。

## 验收标准

| 类型 | 验收点 |
|---|---|
| 正常 | 模型发起 `confirm_weather` 后回复停驻，Tool 未执行；确认后同一 `reply_id` 继续执行 Tool，最终回复包含 Tool 结果。 |
| 正常 | `structured_schema=WeatherReport` 返回可校验的 Pydantic 数据。 |
| 异常 | 拒绝确认时 Tool 不执行，状态为 `DENIED`；确认结果的 `tool_call.id` 与挂起调用不匹配时抛 `ValueError`。 |
| 并发 | 两个 Agent 同时停驻和恢复时，`reply_id`、`AgentState`、Tool 调用次数互不串扰。 |

## 已验证结果（2026-11-17）

- `test_lesson.py`：11 项通过。覆盖配置读取、真实 Agent 装配、HITL 停驻、确认执行、拒绝、错误 `tool_call.id`、结构化输出校验、并发隔离。
- 测试使用脚本化 `ChatModelBase` 与真实 `Agent`/`Toolkit`/`Permission` 组件，不访问网络。
- 真实模型场景此前已按 `--scenario react|structured|interrupt` 验证，记录见 `learning-notes/进度与验收.md`。
- 本课日志改用标准库 `logging`，不再依赖 `loguru`。

## 本课结论

HITL 不是 Tool 自己弹窗，而是 `Agent.reply_stream` 在权限裁决为 `ASK` 时把回复挂起，并由外层用 `UserConfirmResultEvent` 恢复同一个 `reply_id`。停驻期间 Tool 不会执行，状态写入 `AgentState.context` 的 `ToolCallBlock.state`，因此确认、拒绝和中断都可以在同一套状态机上验证。
