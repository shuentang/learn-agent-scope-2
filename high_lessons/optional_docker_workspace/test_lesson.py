import tempfile
import unittest
from pathlib import Path

from lesson import docker_daemon_status, manager_workspace_path, workspace_isolation


class DockerWorkspaceLessonTests(unittest.TestCase):
    def test_normal_workspace_path_and_isolation(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(
                manager_workspace_path(temp, "user-a/session-1"),
                manager_workspace_path(temp, "user-a") / "session-1",
            )
            self.assertTrue(workspace_isolation(temp, "a", "b"))

    def test_path_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                manager_workspace_path(temp, "..\\outside")

    def test_live_check_is_read_only(self):
        ok, detail = docker_daemon_status()
        self.assertIsInstance(ok, bool)
        self.assertIsInstance(detail, str)


if __name__ == "__main__":
    unittest.main()
