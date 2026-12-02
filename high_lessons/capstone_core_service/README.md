# 核心服务综合串联

本课把前面几课的边界串成一个最小 FastAPI 服务：

`request → user/session 校验 → SessionStore 串行 → Workspace 路径解析 → Agent 事件流适配 → SSE`

`AgentEvent` 生产器在本课用本地 async generator 表示，便于验证正常流、异常和
客户端关闭。生产服务仍需接入 AgentScope `Agent.reply_stream()`、Storage、MessageBus
和真实 WorkspaceManager。

```powershell
agentscope\.venv\Scripts\python.exe -m unittest discover -s high_lessons\capstone_core_service -p test_lesson.py -q
agentscope\.venv\Scripts\python.exe high_lessons\capstone_core_service\demo.py
```

验收重点：同一 Session 串行、不同 Session 隔离、异常事件稳定化、SSE generator
关闭后释放锁，以及 workspace 路径不允许越界。
