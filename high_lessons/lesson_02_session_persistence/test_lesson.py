"""高级第 2 课：正常、异常、并发与重启恢复测试。"""
import asyncio
import tempfile
import unittest
from pathlib import Path

from lesson import SQLiteSessionLesson


class TestSQLiteSessionLesson(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Path(self.temp_dir.name) / "sessions.sqlite3"
        self.lesson = SQLiteSessionLesson(self.database)
        await self.lesson.open()

    async def asyncTearDown(self) -> None:
        await self.lesson.close()
        self.temp_dir.cleanup()

    async def test_normal_turn_persists_only_its_session_messages(self) -> None:
        result = await self.lesson.run_turn("alice", "repair-agent", "car-a", "P0302")
        restored = await self.lesson.restore("alice", "repair-agent", "car-a")
        self.assertEqual(result.messages, ("P0302", "已保存：P0302"))
        self.assertEqual(restored.messages, result.messages)

    async def test_blank_text_is_rejected_without_creating_session(self) -> None:
        with self.assertRaisesRegex(ValueError, "text 不能为空"):
            await self.lesson.run_turn("alice", "repair-agent", "car-a", "  ")
        self.assertIsNone(await self.lesson.restore("alice", "repair-agent", "car-a"))

    async def test_same_session_turns_are_serialized(self) -> None:
        first = asyncio.create_task(
            self.lesson.run_turn("alice", "repair-agent", "car-a", "first", hold_seconds=0.05),
        )
        await asyncio.sleep(0.01)
        second = asyncio.create_task(self.lesson.run_turn("alice", "repair-agent", "car-a", "second"))
        first_result, second_result = await asyncio.gather(first, second)
        self.assertLessEqual(first_result.finished_at, second_result.started_at)
        self.assertEqual(
            self.lesson.timeline,
            [("start", "car-a", "first"), ("end", "car-a", "first"), ("start", "car-a", "second"), ("end", "car-a", "second")],
        )
        self.assertEqual(second_result.messages, ("first", "已保存：first", "second", "已保存：second"))

    async def test_cross_session_isolation_and_concurrency(self) -> None:
        first, second = await asyncio.gather(
            self.lesson.run_turn("alice", "repair-agent", "car-a", "A", hold_seconds=0.05),
            self.lesson.run_turn("bob", "repair-agent", "car-a", "B", hold_seconds=0.05),
        )
        self.assertLess(first.started_at, second.finished_at)
        self.assertLess(second.started_at, first.finished_at)
        self.assertEqual(first.messages, ("A", "已保存：A"))
        self.assertEqual(second.messages, ("B", "已保存：B"))

    async def test_restart_restores_state_but_not_runtime_object(self) -> None:
        before = await self.lesson.run_turn("alice", "repair-agent", "car-a", "P0171")
        await self.lesson.close()
        reopened = SQLiteSessionLesson(self.database)
        await reopened.open()
        try:
            after = await reopened.restore("alice", "repair-agent", "car-a")
            self.assertEqual(after.messages, before.messages)
            self.assertNotEqual(after.runtime_id, before.runtime_id)
        finally:
            await reopened.close()
        self.lesson = SQLiteSessionLesson(self.database)
        await self.lesson.open()


if __name__ == "__main__":
    unittest.main()
