import asyncio
import tempfile
import unittest
from pathlib import Path

from lesson import CoreService, format_sse


class CoreServiceLessonTests(unittest.IsolatedAsyncioTestCase):
    async def test_normal_stream_contains_workspace_and_end(self):
        with tempfile.TemporaryDirectory() as temp:
            service = CoreService(temp)
            events = [event async for event in service.events("u1", "s1", "hello")]
        self.assertEqual(events[0]["type"], "session_started")
        self.assertEqual(events[1]["type"], "workspace_selected")
        self.assertEqual(events[-1]["type"], "reply_end")
        self.assertIn("u1", events[1]["path"])

    async def test_failure_is_stable_and_does_not_expose_exception(self):
        with tempfile.TemporaryDirectory() as temp:
            events = [event async for event in CoreService(temp).events("u1", "s1", "__fail__")]
        self.assertEqual(events[-1], {"type": "agent_stream_failed", "message": "agent stream failed"})

    async def test_same_session_is_serialized_and_different_users_are_isolated(self):
        with tempfile.TemporaryDirectory() as temp:
            service = CoreService(temp)

            async def run(user, prompt):
                return [event async for event in service.events(user, "same", prompt)]

            await asyncio.gather(run("a", "one"), run("a", "two"), run("b", "other"))
            self.assertEqual(service.sessions.records[("a", "same")].context, ["one", "two"])
            self.assertEqual(service.sessions.records[("b", "same")].context, ["other"])

    async def test_invalid_input_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                [event async for event in CoreService(temp).events("", "s1", "hello")]

    def test_sse_wire_format(self):
        wire = format_sse({"type": "message", "content": "ok"})
        self.assertTrue(wire.startswith("event: message\n"))
        self.assertTrue(wire.endswith("\n\n"))


if __name__ == "__main__":
    unittest.main()
