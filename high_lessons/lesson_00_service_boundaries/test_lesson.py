"""高级第 0 课：只验证 App Factory 与服务层边界。"""
import tempfile
import unittest
from typing import Any

from fastapi.testclient import TestClient

from agentscope.app.message_bus import InMemoryMessageBus
from agentscope.app.storage import RedisStorage

from lesson import build_app, inspect_app


class FakeStorage(RedisStorage):
    """使用 fakeredis，禁止课程测试连接外部 Redis。"""

    def __init__(self) -> None:
        super().__init__()
        self._fake_client = object()

    async def __aenter__(self) -> "FakeStorage":
        self._client = self._fake_client
        return self

    async def aclose(self) -> None:
        self._client = None


class TestServiceBoundaries(unittest.TestCase):
    def setUp(self) -> None:
        self.workdir = self.enterContext(tempfile.TemporaryDirectory())
        self.storage = FakeStorage()
        self.message_bus = InMemoryMessageBus()
        self.app = build_app(self.storage, self.message_bus, self.workdir)

    def test_factory_registers_routes_and_shared_dependencies(self) -> None:
        description = inspect_app(self.app)
        self.assertIn("/health", description["routes"])
        self.assertEqual(description["state"]["storage"], "FakeStorage")
        self.assertEqual(description["state"]["message_bus"], "InMemoryMessageBus")
        self.assertEqual(
            description["state"]["workspace_manager"],
            "LocalWorkspaceManager",
        )
        self.assertIsNone(description["state"]["knowledge_base_manager"])

    def test_lifespan_makes_health_dependencies_ready(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/health", headers={"X-User-ID": "student-a"})
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["components"]["storage"], "ok")
        self.assertEqual(payload["components"]["message_bus"], "ok")
        self.assertEqual(payload["components"]["workspace_manager"], "ok")

    def test_isolated_apps_do_not_share_dependency_instances(self) -> None:
        other_dir = self.enterContext(tempfile.TemporaryDirectory())
        other_app = build_app(
            FakeStorage(),
            InMemoryMessageBus(),
            other_dir,
        )
        self.assertIsNot(other_app.state.storage, self.app.state.storage)
        self.assertIsNot(other_app.state.message_bus, self.app.state.message_bus)
        self.assertIsNot(
            other_app.state.workspace_manager,
            self.app.state.workspace_manager,
        )


if __name__ == "__main__":
    unittest.main()
