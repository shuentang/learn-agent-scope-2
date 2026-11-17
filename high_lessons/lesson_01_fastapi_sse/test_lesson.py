"""高级第 1 课：SSE 正常、异常、断连和隔离测试。"""
import asyncio
import json
import unittest
from collections.abc import AsyncIterator

from fastapi.testclient import TestClient

from agentscope.event import ReplyEndEvent, ReplyStartEvent, TextBlockDeltaEvent
from agentscope.types import ReplyFinishedReason

from lesson import create_app, stream_agent_events


class FakeRequest:
    def __init__(self, disconnected: bool = False) -> None:
        self.disconnected = disconnected

    async def is_disconnected(self) -> bool:
        return self.disconnected


class FakeAgent:
    def __init__(self, *, fail: bool = False, delay: float = 0) -> None:
        self.fail = fail
        self.delay = delay
        self.closed = False

    async def _events(self, _input: object) -> AsyncIterator[object]:
        try:
            yield ReplyStartEvent(session_id="temporary", reply_id="reply-1", name="mock")
            if self.delay:
                await asyncio.sleep(self.delay)
            if self.fail:
                raise RuntimeError("model secret detail")
            yield TextBlockDeltaEvent(reply_id="reply-1", block_id="text-1", delta="P0302")
            yield ReplyEndEvent(
                session_id="temporary",
                reply_id="reply-1",
                finished_reason=ReplyFinishedReason.COMPLETED,
            )
        finally:
            self.closed = True

    def reply_stream(self, inputs: object) -> AsyncIterator[object]:
        return self._events(inputs)


def event_names(raw: str) -> list[str]:
    return [line.removeprefix("event: ") for line in raw.splitlines() if line.startswith("event: ")]


class TestSSEBridge(unittest.IsolatedAsyncioTestCase):
    async def test_disconnect_closes_upstream_stream(self) -> None:
        agent = FakeAgent()
        stream = stream_agent_events(FakeRequest(disconnected=True), agent, "hello")
        self.assertEqual([item async for item in stream], [])
        self.assertTrue(agent.closed)

    async def test_concurrent_requests_use_independent_agents(self) -> None:
        first, second = FakeAgent(delay=0.01), FakeAgent(delay=0.01)
        first_events, second_events = await asyncio.gather(
            anext(stream_agent_events(FakeRequest(), first, "a")),
            anext(stream_agent_events(FakeRequest(), second, "b")),
        )
        self.assertIn("REPLY_START", first_events)
        self.assertIn("REPLY_START", second_events)
        self.assertIsNot(first, second)


class TestSSEEndpoint(unittest.TestCase):
    def test_normal_events_preserve_agent_event_type(self) -> None:
        with TestClient(create_app(FakeAgent)) as client:
            response = client.post("/reply/stream", json={"question": "P0302"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"].split(";")[0], "text/event-stream")
        self.assertEqual(event_names(response.text), ["REPLY_START", "TEXT_BLOCK_DELTA", "REPLY_END"])
        payloads = [
            json.loads(line.removeprefix("data: "))
            for line in response.text.splitlines()
            if line.startswith("data: ")
        ]
        self.assertEqual(payloads[1]["delta"], "P0302")

    def test_failure_returns_sanitized_sse_error(self) -> None:
        with TestClient(create_app(lambda: FakeAgent(fail=True))) as client:
            response = client.post("/reply/stream", json={"question": "P0302"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(event_names(response.text), ["REPLY_START", "error"])
        self.assertIn('"code": "agent_stream_failed"', response.text)
        self.assertNotIn("model secret detail", response.text)


if __name__ == "__main__":
    unittest.main()
