"""将 AgentScope 事件流映射到带 OTel span 的 SSE。"""

from __future__ import annotations

import json
from contextlib import aclosing
from collections.abc import AsyncIterator, Callable
from uuid import uuid4

from fastapi import FastAPI, Header, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .observability import (
    InMemorySessionWriter,
    Retriever,
    SessionWriter,
    TraceIdentity,
    default_retriever,
    request_span,
    trace_retrieval,
    trace_session_write,
    trace_sse_event,
)


class StreamAgent:
    """最小 Agent 协议，避免本课绑定某个具体模型实现。"""

    def reply_stream(self, inputs) -> AsyncIterator: ...


class ObservedStreamRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    user_id: str = Field(min_length=1, max_length=128)
    session_id: str = Field(min_length=1, max_length=128)


def encode_sse(event_name: str, payload: dict) -> str:
    return f"event: {event_name}\\ndata: {json.dumps(payload, ensure_ascii=False)}\\n\\n"


async def stream_observed_events(
    request: Request,
    agent: StreamAgent,
    body: ObservedStreamRequest,
    request_id: str,
    retrieve: Retriever = default_retriever,
    write_session: SessionWriter | None = None,
) -> AsyncIterator[str]:
    """创建完整树：HTTP → RAG / Agent / SSE → Session。"""
    from agentscope.message import UserMsg
    from opentelemetry.trace import Status, StatusCode
    from .observability import tracer

    writer = write_session or InMemorySessionWriter()
    identity = TraceIdentity(request_id, body.user_id, body.session_id)
    async with request_span(identity, body.question):
        try:
            await trace_retrieval(body.question, retrieve)
            async with aclosing(agent.reply_stream(UserMsg(name="user", content=body.question))) as events:
                async for event in events:
                    if await request.is_disconnected():
                        with tracer().start_as_current_span("sse.disconnect") as span:
                            span.set_status(Status(StatusCode.ERROR, "client_disconnected"))
                            span.set_attribute("error.code", "client_disconnected")
                        return
                    trace_sse_event(event)
                    yield encode_sse(str(event.type), event.model_dump(mode="json"))
            await trace_session_write(identity, body.question, writer)
        except Exception:
            with tracer().start_as_current_span("sse.error") as span:
                span.set_status(Status(StatusCode.ERROR, "agent_stream_failed"))
                span.set_attribute("error.code", "agent_stream_failed")
            yield encode_sse("error", {"code": "agent_stream_failed"})


def create_app(
    agent_factory: Callable[[], StreamAgent],
    retrieve: Retriever = default_retriever,
    write_session: SessionWriter | None = None,
) -> FastAPI:
    app = FastAPI(title="Lesson 04 Observability")

    @app.post("/reply/stream")
    async def reply_stream(
        body: ObservedStreamRequest,
        request: Request,
        x_request_id: str | None = Header(default=None),
    ) -> StreamingResponse:
        return StreamingResponse(
            stream_observed_events(
                request, agent_factory(), body, x_request_id or uuid4().hex,
                retrieve, write_session,
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return app
