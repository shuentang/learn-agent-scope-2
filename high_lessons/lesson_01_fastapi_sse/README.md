# 高级第 1 课：FastAPI + AgentScope + SSE

## 目标

本课把临时 Agent 的 `reply_stream()` 映射为 `POST /reply/stream` 的 SSE 响应。没有 Session、Storage、MessageBus 或真实模型；这些内容留给高级第 2 课。

## 调用链

```text
POST /reply/stream
        |
        v
UserMsg(question) -> agent.reply_stream()
        |
        v
AgentEvent.model_dump(mode="json")
        |
        v
event: <AgentEvent.type>\ndata: <JSON>\n\n
```

断连检查发生在每个事件发送前。发生断连或消费停止时，`aclosing()` 会关闭上游 `reply_stream()`；异常统一映射为 `event: error`，不发送内部异常细节。

## 验收

| 类型 | 验收点 |
|---|---|
| 正常 | `REPLY_START`、文本增量与 `REPLY_END` 保留为对应 SSE event 名称。 |
| 异常 | 上游异常产生脱敏的 `error` 事件，不泄露异常文本。 |
| 并发 | 两个请求使用不同的临时 Agent 实例。 |
| 断连 | 断连时停止发送并关闭上游异步生成器。 |

## 运行

从 `agentscope/` 执行：

```powershell
.venv/Scripts/python.exe -m unittest discover -s ../high_lessons/lesson_01_fastapi_sse -p test_lesson.py -q

# 四个验收场景的可读演示
.venv/Scripts/python.exe ../high_lessons/lesson_01_fastapi_sse/demo.py --mode normal
.venv/Scripts/python.exe ../high_lessons/lesson_01_fastapi_sse/demo.py --mode error
.venv/Scripts/python.exe ../high_lessons/lesson_01_fastapi_sse/demo.py --mode disconnect
.venv/Scripts/python.exe ../high_lessons/lesson_01_fastapi_sse/demo.py --mode concurrent
```

`demo.py` 只复用 `lesson.py` 的 SSE 桥接，`DemoAgent` 负责按场景产生可控的 AgentScope 事件。它不启动 Web 服务；`test_lesson.py` 继续承担自动验收。

## 源码依据

- `agentscope/src/agentscope/agent/_agent.py::Agent.reply_stream`
- `agentscope/src/agentscope/event/_event.py::EventBase` 及各 `AgentEvent`
- `agentscope/src/agentscope/app/_router/_chat.py`、`_service/_chat.py`：当前内置服务使用 MessageBus 驱动的 session SSE；本课不复用该持久化路径。
