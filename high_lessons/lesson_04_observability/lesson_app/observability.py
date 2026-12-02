"""请求、SSE、RAG 与 Session 的应用层 OpenTelemetry span。"""

from __future__ import annotations

import hashlib
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, AsyncIterator, Awaitable, Callable, Protocol

from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import SpanProcessor, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import Status, StatusCode


TRACER_NAME = "agentscope-course.lesson04"
_SENSITIVE_ATTRIBUTE_KEYS = {
    "gen_ai.input.messages",
    "gen_ai.output.messages",
    "gen_ai.tool.call.arguments",
    "gen_ai.tool.call.result",
    "gen_ai.tool.definitions",
}


@dataclass(frozen=True)
class TraceIdentity:
    """调用链关联信息；用户与 session 标识只以哈希形式写入 span。"""

    request_id: str
    user_id: str
    session_id: str


class Retriever(Protocol):
    async def __call__(self, question: str) -> list[dict[str, str]]: ...


class SessionWriter(Protocol):
    async def __call__(self, user_id: str, session_id: str, question: str) -> None: ...


def _opaque(value: str) -> str:
    """生成稳定但不可逆的关联值，避免向 exporter 发送原始身份标识。"""
    return hashlib.blake2s(value.encode("utf-8"), digest_size=12).hexdigest()


def _safe_error(span, code: str) -> None:
    """只写稳定错误码，不能把异常文本和潜在敏感数据写入 trace。"""
    span.set_status(Status(StatusCode.ERROR, code))
    span.set_attribute("error.code", code)


class RedactingSpanProcessor(SpanProcessor):
    """在 exporter 接收前移除框架自动写入的提示词和 Tool 原文。"""

    def on_start(self, span, parent_context=None) -> None:
        return None

    def on_end(self, span) -> None:
        attributes = getattr(span, "_attributes", None)
        if attributes is not None:
            # ReadableSpan 冻结了 BoundedAttributes 的映射接口；导出前仅在
            # 处理器内部操作其承载字典，避免让框架的安全属性泄漏到 exporter。
            attributes = getattr(attributes, "_dict", attributes)
            for key in _SENSITIVE_ATTRIBUTE_KEYS:
                attributes.pop(key, None)
            for key in tuple(attributes):
                if any(token in key.lower() for token in ("api_key", "secret", "password", "authorization")):
                    attributes.pop(key, None)
        # AgentScope 会在异常场景记录 OpenTelemetry exception event；其文本
        # 可能包含 prompt 或 provider 返回，因此本课导出前完全删除它。
        events = getattr(span, "_events", None)
        if events:
            span._events = [event for event in events if event.name != "exception"]

    def shutdown(self) -> None:
        return None

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True


def setup_local_tracing() -> InMemorySpanExporter:
    """配置本地内存 exporter，供课程测试和 demo 检查 span 树。"""
    provider = trace.get_tracer_provider()
    if not isinstance(provider, TracerProvider):
        trace.set_tracer_provider(
            TracerProvider(
                resource=Resource.create({"service.name": "agentscope-lesson04"}),
            ),
        )
        provider = trace.get_tracer_provider()
    exporter = InMemorySpanExporter()
    provider.add_span_processor(RedactingSpanProcessor())
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    return exporter


def tracer():
    return trace.get_tracer(TRACER_NAME)


def _request_attributes(identity: TraceIdentity, question: str) -> dict[str, str | int]:
    return {
        "http.request_id": identity.request_id,
        "enduser.id.hash": _opaque(identity.user_id),
        "agentscope.session_id.hash": _opaque(identity.session_id),
        "gen_ai.input.length": len(question),
    }


@asynccontextmanager
async def request_span(identity: TraceIdentity, question: str) -> AsyncIterator[None]:
    """建立 HTTP 根 span；问题正文不作为属性或事件导出。"""
    with tracer().start_as_current_span(
        "http.request",
        attributes=_request_attributes(identity, question),
    ) as span:
        try:
            yield
        except BaseException:
            _safe_error(span, "request_failed")
            raise


async def trace_retrieval(question: str, retrieve: Retriever) -> list[dict[str, str]]:
    """记录检索次数和结果数量，不记录查询全文或知识片段正文。"""
    with tracer().start_as_current_span(
        "rag.retrieve",
        attributes={"gen_ai.input.length": len(question)},
    ) as span:
        try:
            results = await retrieve(question)
            span.set_attribute("rag.result.count", len(results))
            return results
        except BaseException:
            _safe_error(span, "rag_retrieval_failed")
            raise


async def trace_session_write(
    identity: TraceIdentity,
    question: str,
    write_session: SessionWriter,
) -> None:
    """记录 Session 写入动作，不导出消息文本。"""
    with tracer().start_as_current_span(
        "session.write",
        attributes={
            "enduser.id.hash": _opaque(identity.user_id),
            "agentscope.session_id.hash": _opaque(identity.session_id),
            "message.length": len(question),
        },
    ) as span:
        try:
            await write_session(identity.user_id, identity.session_id, question)
        except BaseException:
            _safe_error(span, "session_write_failed")
            raise


def trace_sse_event(event: Any) -> None:
    """为已发送的 SSE 事件建立子 span，保存关联 ID 而不保存内容。"""
    attributes: dict[str, str] = {"agentscope.sse.event_type": str(event.type)}
    for source, target in (
        ("reply_id", "agentscope.agent.reply_id"),
        ("tool_call_id", "gen_ai.tool.call.id"),
    ):
        value = getattr(event, source, None)
        if value:
            attributes[target] = str(value)
    with tracer().start_as_current_span("sse.event", attributes=attributes):
        pass


async def default_retriever(_question: str) -> list[dict[str, str]]:
    """用于本课离线 demo 的确定性检索适配器。"""
    return [{"code": "P0302"}]


class InMemorySessionWriter:
    """课程 demo 的 Session 写入端；键按 user/session 隔离。"""

    def __init__(self) -> None:
        self.records: dict[tuple[str, str], list[str]] = {}

    async def __call__(self, user_id: str, session_id: str, question: str) -> None:
        self.records.setdefault((user_id, session_id), []).append(question)
