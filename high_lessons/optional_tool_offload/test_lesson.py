import asyncio
import unittest

from lesson import LocalOffloadRunner, OffloadResult, ToolDescriptor, should_offload


class ToolOffloadLessonTests(unittest.IsolatedAsyncioTestCase):
    async def test_normal_tool_is_offloaded_after_timeout_and_can_finish(self):
        runner = LocalOffloadRunner()

        async def slow() -> str:
            await asyncio.sleep(0.03)
            return "done"

        result = await runner.run(ToolDescriptor("slow"), slow, timeout=0.001)
        self.assertIsInstance(result, OffloadResult)
        self.assertEqual(await runner.wait(result.task_id), "done")

    async def test_state_and_external_tools_are_synchronous(self):
        runner = LocalOffloadRunner()
        for tool in (
            ToolDescriptor("state", is_state_injected=True),
            ToolDescriptor("external", is_external_tool=True),
        ):
            self.assertFalse(should_offload(tool))
            result = await runner.run(tool, lambda: asyncio.sleep(0, result="ok"), 0.001)
            self.assertEqual(result, "ok")

    async def test_cancel_background_task(self):
        runner = LocalOffloadRunner()

        async def never() -> str:
            await asyncio.sleep(10)
            return "unreachable"

        result = await runner.run(ToolDescriptor("never"), never, timeout=0.001)
        self.assertIsInstance(result, OffloadResult)
        self.assertTrue(runner.cancel(result.task_id))
        with self.assertRaises(asyncio.CancelledError):
            await runner.wait(result.task_id)


if __name__ == "__main__":
    unittest.main()
