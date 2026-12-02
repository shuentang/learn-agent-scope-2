# 高级第 4 课：OpenTelemetry / Langfuse 的 Trace 关联

## 这节课解决什么问题

第 1 课已经把 AgentScope `reply_stream()` 转为 SSE，第 2 课保存 Session，第 3 课完成真实 RAG 服务。本课为一次请求建立完整 Trace：请求进入、RAG 检索、Agent 模型和 Tool、SSE 事件、Session 写入都能在同一条调用树中定位。

本课使用 AgentScope 当前源码内置的 `TracingMiddleware`，再补充 FastAPI/SSE、RAG 和 Session 的应用层 span。

## 先看全局流程

```text
POST /reply/stream
  └─ http.request                 request_id、user/session 哈希、输入长度
      ├─ rag.retrieve              查询长度、命中数量
      ├─ invoke_agent ...          AgentScope TracingMiddleware
      │   ├─ chat <model>          AgentScope 模型 span
      │   └─ execute_tool <name>   AgentScope Tool span
      ├─ sse.event × N             event.type、reply_id、tool_call_id
      └─ session.write             user/session 哈希、消息长度
```

`http.request` 是根 span。RAG、Agent、SSE 和 Session 都在这个根 span 下。`reply_id` 同时存在于 Agent reply span 和 SSE event span，使用它可以将浏览器收到的事件与 Agent 的执行过程对应起来。

## 先读哪些代码

1. `lesson_app/observability.py`：本课的 request、RAG、SSE、Session span，以及脱敏规则。
2. `lesson_app/service.py`：FastAPI 请求如何建立根 span，再流式转发 AgentScope 事件。
3. `lesson_app/demo_agent.py`：离线 ScriptedChatModel 和 Tool，用于产生真实 AgentScope middleware span。
4. `lesson.py`：如何运行可检查的本地 demo。

源码依据：

- `agentscope/src/agentscope/middleware/_tracing/_trace.py::TracingMiddleware`：Agent reply、模型调用、Tool 执行 span。
- `agentscope/src/agentscope/middleware/_tracing/_attributes.py::SpanAttributes`：`agentscope.agent.reply_id` 与 `gen_ai.tool.call.id` 的属性名。
- `agentscope/src/agentscope/event/_event.py`：SSE 事件的 `type`、`reply_id` 与 Tool 调用关联字段。

## 运行前准备

从 `agentscope/` 目录执行，使用课程 checkout 自带虚拟环境：

```powershell
$env:PYTHONPATH = "$PWD\src"
.\Scripts\python.exe -m unittest discover -s ..\high_lessons\lesson_04_observability -p test_lesson.py -q
.\Scripts\python.exe ..\high_lessons\lesson_04_observability\lesson.py --mode demo
```

本课使用 `InMemorySpanExporter`，不向外部发送 trace。`.env` 中的 `LANGFUSE_*` 不读取，也不会输出。课程当前依赖包含 OpenTelemetry；本地没有 Langfuse SDK，因此不能将 “Langfuse 已接通” 写为完成。

## 预期输出与核对

`demo` 应输出：

- `status_code: 200`；
- `sse_event_count` 大于 0；
- `span_names` 至少包含 `http.request`、`rag.retrieve`、`invoke_agent`、`chat lesson04-scripted`、`execute_tool lookup_dtc`、`sse.event`、`session.write`；
- `session_records: 1`；
- `contains_question: false`，证明完整问题没有写入 span 属性。

## 异常、断连与并发

- Agent 异常：客户端只收到 `agent_stream_failed`。span 仅写同名错误码，不能记录异常详情。
- 客户端断连：创建 `sse.disconnect` span，标记 `client_disconnected`，不会继续写 Session。
- 并发：测试并发执行两个 user/session scope，检查 Session 记录不会串扰。
- 脱敏：测试在所有 span 属性中搜索完整问题、用户邮箱和模拟 API key，必须找不到。

## 本课边界

- 本课已验证 AgentScope 的 OTel middleware 与本地内存 exporter。
- 本课未向 Langfuse 生产实例发送 trace；Langfuse exporter、采样配置、持久化 trace 检索和 Docker 部署进入第 6 课。
- 本课不验证 RedisMessageBus。真实 Redis 跨进程投递进入第 6 课，认证与 Resource Access Policy 在第 5 课。
