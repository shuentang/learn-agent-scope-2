"""高级第 4 课离线验收：span 关联、异常、并发和脱敏。"""

from __future__ import annotations

import asyncio
import unittest
from collections.abc import AsyncIterator

from fastapi.testclient import TestClient

from agentscope.event import ReplyEndEvent, ReplyStartEvent, TextBlockDeltaEvent
from agentscope.message import UserMsg
from agentscope.types import ReplyFinishedReason

from lesson_app.demo_agent import build_demo_agent
from lesson_app.observability import InMemorySessionWriter, setup_local_tracing
from lesson_app.service import ObservedStreamRequest, create_app, stream_observed_events


class FakeRequest:
    def __init__(self, disconnected: bool = False) -> None:
        self.disconnected = disconnected

    async def is_disconnected(self) -> bool:
        return self.disconnected


class FakeAgent:
    async def _events(self, _input) -> AsyncIterator:
        yield ReplyStartEvent(session_id="s", reply_id="reply-1", name="fake")
        yield TextBlockDeltaEvent(reply_id="reply-1", block_id="text-1", delta="P0302")
        yield ReplyEndEvent(session_id="s", reply_id="reply-1", finished_reason=ReplyFinishedReason.COMPLETED)

    def reply_stream(self, inputs) -> AsyncIterator:
        return self._events(inputs)


class FailingAgent:
    async def _events(self, _input) -> AsyncIterator:
        raise RuntimeError("api_key=must-not-export")
        yield  # pragma: no cover

    def reply_stream(self, inputs) -> AsyncIterator:
        return self._events(inputs)


class ObservabilityLessonTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.exporter = setup_local_tracing()

    def _spans(self):
        return self.exporter.get_finished_spans()

    async def test_request_sse_rag_session_spans_are_linked_and_redacted(self) -> None:
        writer = InMemorySessionWriter()
        body = ObservedStreamRequest(question="private-question-123", user_id="alice@example.test", session_id="vehicle-1")
        output = [item async for item in stream_observed_events(FakeRequest(), FakeAgent(), body, "req-1", write_session=writer)]
        spans = self._spans()
        names = [span.name for span in spans]
        self.assertEqual(len(output), 3)
        self.assertTrue({"http.request", "rag.retrieve", "sse.event", "session.write"}.issubset(names))
        self.assertIn(("alice@example.test", "vehicle-1"), writer.records)
        rendered = " ".join(str(span.attributes) for span in spans)
        self.assertNotIn("private-question-123", rendered)
        self.assertNotIn("alice@example.test", rendered)
        self.assertIn("agentscope.agent.reply_id", rendered)

    async def test_model_and_tool_spans_come_from_agentscope_tracing_middleware(self) -> None:
        agent = build_demo_agent()
        events = [event async for event in agent.reply_stream(UserMsg(name="user", content="P0302"))]
        names = [span.name for span in self._spans()]
        self.assertTrue(events)
        self.assertTrue(any(name.startswith("invoke_agent") for name in names))
        self.assertTrue(any(name.startswith("chat lesson04-scripted") for name in names))
        self.assertTrue(any(name.startswith("execute_tool lookup_dtc") for name in names))

    async def test_disconnect_marks_span_and_stops_before_session_write(self) -> None:
        writer = InMemorySessionWriter()
        body = ObservedStreamRequest(question="P0302", user_id="u", session_id="s")
        output = [item async for item in stream_observed_events(FakeRequest(True), FakeAgent(), body, "req-2", write_session=writer)]
        spans = self._spans()
        self.assertEqual(output, [])
        self.assertEqual(writer.records, {})
        self.assertTrue(any(span.name == "sse.disconnect" and span.attributes.get("error.code") == "client_disconnected" for span in spans))

    async def test_failure_does_not_export_secret(self) -> None:
        body = ObservedStreamRequest(question="P0302", user_id="u", session_id="s")
        output = [item async for item in stream_observed_events(FakeRequest(), FailingAgent(), body, "req-3")]
        rendered = " ".join(str(span.attributes) for span in self._spans())
        self.assertEqual(len(output), 1)
        self.assertIn("agent_stream_failed", output[0])
        self.assertNotIn("must-not-export", rendered)

    async def test_concurrent_requests_do_not_share_session_scope(self) -> None:
        writer = InMemorySessionWriter()
        async def run(user: str, session: str):
            body = ObservedStreamRequest(question="P0302", user_id=user, session_id=session)
            return [item async for item in stream_observed_events(FakeRequest(), FakeAgent(), body, f"req-{user}", write_session=writer)]
        first, second = await asyncio.gather(run("u1", "s1"), run("u2", "s2"))
        self.assertEqual(len(first), 3)
        self.assertEqual(len(second), 3)
        self.assertEqual(set(writer.records), {("u1", "s1"), ("u2", "s2")})


class EndpointTest(unittest.TestCase):
    def test_endpoint_emits_sse_and_request_id_is_trace_attribute(self) -> None:
        exporter = setup_local_tracing()
        with TestClient(create_app(FakeAgent)) as client:
            response = client.post("/reply/stream", headers={"X-Request-Id": "request-abc"}, json={"question": "P0302", "user_id": "u", "session_id": "s"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("event: REPLY_START", response.text)
        request = next(span for span in exporter.get_finished_spans() if span.name == "http.request")
        self.assertEqual(request.attributes["http.request_id"], "request-abc")


if __name__ == "__main__":
    unittest.main()
