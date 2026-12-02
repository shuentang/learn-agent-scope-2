# ToolOffloadMiddleware

本课把 AgentScope 的 ToolOffload 分成两个决策：

- 普通耗时工具超时后继续在后台执行，结果通过 session inbox + wakeup 回传。
- `is_state_injected` 和 `is_external_tool` 工具保持同步执行，避免状态竞争或丢失外部确认语义。

源码依据：`agentscope/app/middleware/_tool_offload_middleware.py` 的
`ToolOffloadMiddleware.on_acting`，以及 `BackgroundTaskManager.register_task`。
本课测试使用纯 Python 决策和后台任务模拟，不连接 Redis，不伪称完成跨进程验收。

```powershell
agentscope\.venv\Scripts\python.exe -m unittest discover -s high_lessons\optional_tool_offload -p test_lesson.py -q
agentscope\.venv\Scripts\python.exe high_lessons\optional_tool_offload\demo.py
```
