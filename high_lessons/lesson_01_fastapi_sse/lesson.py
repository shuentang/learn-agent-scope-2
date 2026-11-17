"""高级第 1 课：将 Agent.reply_stream() 映射为 SSE。"""
import json
from contextlib import aclosing
from collections.abc import AsyncIterator, Callable
from typing import Any, Protocol

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agentscope.event import AgentEvent
from agentscope.message import UserMsg


class StreamAgent(Protocol):
    """本课所需的 Agent 最小协议。"""

    def reply_stream(self, inputs: UserMsg) -> AsyncIterator[AgentEvent]:
        """产生 AgentScope 事件流。"""


class StreamRequest(BaseModel):
    """不包含 user/session 持久化语义的临时请求。"""

    question: str = Field(min_length=1, max_length=1000)


def encode_sse(event_name: str, data: dict[str, Any]) -> str:
    """编码单条 SSE，不将异常内部信息发送给客户端。"""
    return f"event: {event_name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def stream_agent_events(
    request: Request,
    agent: StreamAgent,
    question: str,
) -> AsyncIterator[str]:
    """转发 AgentScope 事件；断连时关闭上游异步生成器。"""
    input_msg = UserMsg(name="user", content=question)
    try:
        async with aclosing(agent.reply_stream(input_msg)) as stream:
            async for event in stream:
                if await request.is_disconnected():
                    break
                payload = event.model_dump(mode="json")
                yield encode_sse(str(event.type), payload)
    except Exception:
        yield encode_sse("error", {"code": "agent_stream_failed"})


def create_app(agent_factory: Callable[[], StreamAgent]) -> FastAPI:
    """创建无状态 SSE 演示应用。"""
    app = FastAPI(title="Lesson 01 SSE")

    @app.post("/reply/stream")
    async def reply_stream(body: StreamRequest, request: Request) -> StreamingResponse:
        return StreamingResponse(
            stream_agent_events(request, agent_factory(), body.question),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return app
