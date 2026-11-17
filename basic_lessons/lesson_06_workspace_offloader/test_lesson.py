"""第 6 课 LocalWorkspace / Offloader 的离线验证。"""
import asyncio
import base64
import binascii
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse

from agentscope.message import Base64Source, DataBlock, TextBlock, ToolResultBlock, UserMsg
from agentscope.message import ToolResultState
from agentscope.workspace import LocalWorkspace


def data_block(payload: bytes = b"diagnosis attachment") -> DataBlock:
    return DataBlock(
        source=Base64Source(
            data=base64.b64encode(payload).decode(),
            media_type="text/plain",
        ),
        name="attachment.txt",
    )


class TestLocalWorkspaceOffloader(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.workspace = LocalWorkspace(workdir=str(self.root))
        await self.workspace.initialize()

    async def asyncTearDown(self) -> None:
        await self.workspace.close()
        self.tempdir.cleanup()

    async def test_context_tool_result_and_data_are_offloaded(self) -> None:
        block = data_block()
        original_source = block.source.model_dump(mode="json")
        context_path = await self.workspace.offload_context(
            "session-a",
            [UserMsg(name="user", content=[TextBlock(text="附件"), block])],
        )
        result_path = await self.workspace.offload_tool_result(
            "session-a",
            ToolResultBlock(
                id="tool-1",
                name="inspect",
                output=[TextBlock(text="已读取。"), block],
                state=ToolResultState.SUCCESS,
            ),
        )

        saved_message = json.loads(Path(context_path).read_text(encoding="utf-8"))
        data_url = saved_message["content"][1]["source"]["url"]
        data_path = self.root / urlparse(data_url).path.lstrip("/")
        self.assertTrue(data_url.startswith("workspace://"))
        self.assertTrue(data_path.is_file())
        self.assertEqual(data_path.read_bytes(), b"diagnosis attachment")
        self.assertEqual(block.source.model_dump(mode="json"), original_source)
        self.assertEqual(Path(result_path).read_text(encoding="utf-8"), "已读取。<data url='" + data_url + "' name='attachment.txt' media_type='text/plain'/>")

    async def test_invalid_base64_raises_without_creating_data_file(self) -> None:
        broken = DataBlock(
            source=Base64Source(data="%%%not-base64%%%", media_type="text/plain"),
        )
        with self.assertRaises((binascii.Error, ValueError)):
            await self.workspace.offload_data_block(broken)
        data_dir = self.root / "data"
        self.assertFalse(data_dir.exists() and any(data_dir.iterdir()))

    async def test_concurrent_sessions_and_purge_are_isolated(self) -> None:
        async def offload(session_id: str, payload: bytes) -> tuple[str, str]:
            context_path = await self.workspace.offload_context(
                session_id,
                [UserMsg(name="user", content=[data_block(payload)])],
            )
            result_path = await self.workspace.offload_tool_result(
                session_id,
                ToolResultBlock(
                    id="same-id",
                    name="inspect",
                    output=payload.decode(),
                    state=ToolResultState.SUCCESS,
                ),
            )
            return context_path, result_path

        first, second = await asyncio.gather(
            offload("session-a", b"A-only"),
            offload("session-b", b"B-only"),
        )
        self.assertIn("session-a", first[0])
        self.assertIn("session-b", second[0])
        self.assertEqual(Path(first[1]).read_text(encoding="utf-8"), "A-only")
        self.assertEqual(Path(second[1]).read_text(encoding="utf-8"), "B-only")

        await self.workspace.purge_session(agent_id="lesson-06", session_id="session-a")
        self.assertFalse((self.root / "sessions" / "session-a").exists())
        self.assertTrue((self.root / "sessions" / "session-b").is_dir())
        self.assertTrue((self.root / "data").is_dir())


if __name__ == "__main__":
    unittest.main()
