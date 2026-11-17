# 第 6 课：Workspace 与 Offloader

## 问题与边界

本课验证 `LocalWorkspace` 如何将压缩 Context、ToolResult 和内联 base64 `DataBlock` 写入本地文件系统。只使用本机临时目录，不使用 Docker、FastAPI、后台任务或真实模型。

`Offloader` 是 `agentscope.workspace._offload_protocol.Offloader` 协议。`ToolOffloadMiddleware` 负责超时工具的后台执行，依赖服务层组件，不属于本课。

## 当前版本与源码依据

- 运行时：`agentscope/.venv/Scripts/python.exe`，Python 3.11.17，AgentScope `2.0.12dev`。
- `agentscope/src/agentscope/workspace/_offload_protocol.py::Offloader`：三个异步卸载接口的协议定义。
- `agentscope/src/agentscope/workspace/_base.py::WorkspaceBase.offload_context`：复制消息，提取嵌套 `DataBlock`，按 session 追加 `context.jsonl`。
- `agentscope/src/agentscope/workspace/_base.py::WorkspaceBase.offload_tool_result`：写入 session 下的 ToolResult 文本文件；重名 ID 自动追加序号。
- `agentscope/src/agentscope/workspace/_base.py::WorkspaceBase.offload_data_block`：base64 内容写入 `data/`，并返回 `workspace://` URL。
- `agentscope/src/agentscope/workspace/_base.py::WorkspaceBase.purge_session` 与 `agentscope/src/agentscope/workspace/_local_workspace.py::LocalWorkspace.reset`：前者清理指定 session，后者清理整个 workspace。
- `agentscope/tests/workspace_local_test.py`：覆盖嵌套媒体、base64 去重、ToolResult、session purge 等当前行为。

## 调用链

```text
Msg / ToolResultBlock / Base64 DataBlock
        |
        v
LocalWorkspace (WorkspaceBase 实现)
        |
        +-- offload_context(session_id, msgs)
        |     -> sessions/<session_id>/context.jsonl
        |
        +-- offload_tool_result(session_id, result)
        |     -> sessions/<session_id>/tool_result-<id>.txt
        |
        +-- offload_data_block(block)
              -> data/<sha256>.<ext>
              -> DataBlock(source=workspace://...)
```

注意：当前源码中 `offload_context()` 和 `offload_tool_result()` 返回本地后端路径，不返回 `workspace://` URL；只有 `offload_data_block()` 返回带 `workspace://` URL 的新 `DataBlock`。

## 运行

从 `agentscope/` 执行：

```powershell
.venv/Scripts/python.exe ../basic_lessons/lesson_06_workspace_offloader/lesson.py --session-id student-a
.venv/Scripts/python.exe -m unittest discover -s ../basic_lessons/lesson_06_workspace_offloader -p test_lesson.py -q
.venv/Scripts/python.exe -m unittest discover -s tests -p workspace_local_test.py -q
```

示例脚本只在本课 `runtime-workspace/` 创建可检查的文件。此目录为运行产物，不提交；需要重新开始时，可删除这个明确目录，不能对工作区根目录执行清理。

## 验收标准

| 类型 | 验收点 |
|---|---|
| 正常 | Context 与 ToolResult 写入各自 session 目录；base64 `DataBlock` 变为可追溯的 `workspace://` URL。 |
| 异常 | 损坏 base64 抛出解码错误，且不产生 data 文件。 |
| 并发 | 两个 session 并发写入后，Context、ToolResult 路径和内容互不串扰。 |
| 生命周期 | `purge_session()` 只删除目标 session 的 Context 与 ToolResult；其他 session 和共享 `data/` 保留。`close()` 只关闭资源；`reset()` 才会清理整个 workspace。 |

## 本课结论

`session_id` 隔离的是 `sessions/<session_id>/` 下的 Context 和 ToolResult；base64 内容按哈希放在 workspace 共享的 `data/` 目录，用于去重。因此 session 清理不会删除仍可能被其他 session 引用的共享数据文件。跨租户文件隔离和容器执行隔离进入后续 `DockerWorkspace + WorkspaceManager` 课程。

## 已验证结果（2026-11-12）

- `test_lesson.py`：3 项通过，覆盖正常卸载、损坏 base64 异常、并发 session 隔离与单 session 清理。
- `agentscope/tests/workspace_local_test.py`：43 项通过，覆盖当前版本的 LocalWorkspace、Offloader、MCP 与 Skill 行为。
- `lesson.py --session-id student-a`：已生成 `sessions/student-a/context.jsonl`、`tool_result-diagnosis-result.txt` 和 `workspace:///data/...txt` 引用。
