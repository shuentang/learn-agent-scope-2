"""第 5 课的离线边界测试。真实 hook 行为由 AgentScope 源码测试覆盖。"""
import asyncio
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from lesson_app.config import Settings
from lesson_app.service import validate_user_id


class RecordingAsyncMemoryClient:
    """仅用于验证 AgentScope 与 Mem0 的调用契约。"""

    def __init__(self) -> None:
        self.search_calls: list[dict] = []
        self.add_calls: list[dict] = []

    async def search(self, query: str, **kwargs: object) -> dict:
        self.search_calls.append({"query": query, **kwargs})
        return {"results": [{"memory": f"memory for {kwargs['filters']['user_id']}"}]}

    async def add(self, messages: list[dict], **kwargs: object) -> dict:
        self.add_calls.append({"messages": messages, **kwargs})
        return {"results": [{"event": "ADD"}]}


class TestLessonConfiguration(unittest.TestCase):
    def test_blank_user_id_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "user_id"):
            validate_user_id("  ")

    def test_user_id_is_normalized(self) -> None:
        self.assertEqual(validate_user_id(" student-a "), "student-a")

    def test_settings_use_lesson_local_memory_directory(self) -> None:
        expected = Path(__file__).resolve().parent / ".mem0"
        required = {
            "LLM_URL": "https://example.invalid",
            "LLM_API_KEY": "test",
            "LLM_MODEL": "test-model",
            "LLM_TIMEOUT_SECONDS": "10",
            "AGENT_MAX_LOOP": "3",
            "DASHSCOPE_API_KEY": "test",
            "DASHSCOPE_EMBEDDING_MODEL": "text-embedding-v4",
        }
        with patch.dict(os.environ, required, clear=True):
            settings = Settings.from_env()
        self.assertEqual(settings.memory_dir, expected)


class TestMem0Isolation(unittest.IsolatedAsyncioTestCase):
    async def test_search_and_write_keep_user_and_agent_scope(self) -> None:
        from agentscope.middleware import Mem0Middleware

        client = RecordingAsyncMemoryClient()
        middleware = Mem0Middleware(
            client=client,
            user_id="student-a",
            agent_id="lesson5-memory-agent",
            mode="static_control",
        )
        memories = await middleware._async_search(
            "我的偏好是什么？",
            user_id="student-a",
            agent_id="lesson5-memory-agent",
        )
        await middleware._async_add(
            [{"role": "user", "content": "我偏好低成本排查"}],
            user_id="student-a",
            agent_id="lesson5-memory-agent",
        )
        self.assertEqual(memories, ["memory for student-a"])
        self.assertEqual(
            client.search_calls[0]["filters"],
            {"user_id": "student-a", "agent_id": "lesson5-memory-agent"},
        )
        self.assertEqual(client.add_calls[0]["user_id"], "student-a")

    async def test_search_failure_is_visible_to_caller(self) -> None:
        from agentscope.middleware import Mem0Middleware

        class FailingClient(RecordingAsyncMemoryClient):
            async def search(self, query: str, **kwargs: object) -> dict:
                raise RuntimeError("memory backend unavailable")

        middleware = Mem0Middleware(
            client=FailingClient(),
            user_id="student-a",
            mode="static_control",
        )
        with self.assertRaisesRegex(RuntimeError, "unavailable"):
            await middleware._async_search("查询", user_id="student-a", agent_id=None)

    async def test_concurrent_users_do_not_share_filters(self) -> None:
        from agentscope.middleware import Mem0Middleware

        client = RecordingAsyncMemoryClient()
        first = Mem0Middleware(client=client, user_id="student-a", agent_id="lesson5-memory-agent")
        second = Mem0Middleware(client=client, user_id="student-b", agent_id="lesson5-memory-agent")
        await asyncio.gather(
            first._async_search("车辆信息", user_id="student-a", agent_id="lesson5-memory-agent"),
            second._async_search("车辆信息", user_id="student-b", agent_id="lesson5-memory-agent"),
        )
        self.assertEqual(
            {call["filters"]["user_id"] for call in client.search_calls},
            {"student-a", "student-b"},
        )


if __name__ == "__main__":
    unittest.main()
