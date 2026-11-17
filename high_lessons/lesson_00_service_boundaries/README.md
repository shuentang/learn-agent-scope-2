# 高级第 0 课：服务层装配与请求边界

## 目标

本课只验证 AgentScope App Factory 的装配边界：`create_app()` 接收 Storage、MessageBus、WorkspaceManager，注册 Router，并在 lifespan 中启动服务层依赖。课程不调用模型，不实现聊天、SSE、Session 恢复或外部 Redis/MySQL。

## 运行

从 `agentscope/` 目录执行：

```powershell
.venv/Scripts/python.exe -m unittest discover -s ../high_lessons/lesson_00_service_boundaries -p test_lesson.py -q
```

测试用不连接服务的 `RedisStorage` 生命周期替身和框架内置 `InMemoryMessageBus`，不会访问 Redis 服务。每次测试使用单独临时 LocalWorkspace 目录。

## 验收

| 类型 | 验收点 |
|---|---|
| 正常 | `create_app()` 注册 `/health`，并挂载 Storage、MessageBus、WorkspaceManager。 |
| 异常 | 不启动 TestClient 时 `/health` 会报告 lifespan 依赖未就绪；本课不将该状态伪装为已启动服务。 |
| 并发/隔离 | 两个独立 App 使用不同的 Storage、MessageBus 和 WorkspaceManager 实例，不共享进程级依赖。 |
| 生命周期 | TestClient 进入 lifespan 后，`/health` 返回 200 且核心组件均为 `ok`。 |

## 源码依据

- `agentscope/src/agentscope/app/_app.py::create_app`
- `agentscope/src/agentscope/app/_lifespan.py::lifespan`
- `agentscope/src/agentscope/app/_router/_health.py::get_health`
- `agentscope/tests/app_sop_router_test.py`

当前 FastAPI 版本将 `include_router()` 结果表示为 `_IncludedRouter`。实验的 `inspect_app()` 会展开其 `original_router.routes`，因此检查到的是实际已注册的端点，而非只统计文档路由。

## 边界结论

`Storage` 保存可持久化业务记录，`MessageBus` 提供实时跨会话投递，`WorkspaceManager` 负责 workspace 生命周期。它们由 App 生命周期统一打开和关闭，Router 通过依赖获取服务。Agent 的请求级或 Session 级归属留到高级第 2 课确定。
