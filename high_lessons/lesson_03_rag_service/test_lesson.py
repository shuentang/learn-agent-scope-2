"""第 3 课离线测试；真实服务验收通过 lesson.py 运行。"""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agentscope.message import TextBlock
from agentscope.rag import Chunk

from lesson_app.checkpoint import CheckpointStore, IndexIdentity
from lesson_app.config import Settings
from lesson_app import service


def settings(path: Path) -> Settings:
    return Settings(
        excel_path=Path("sae.xlsx"), milvus_uri="http://localhost:19530",
        milvus_token="test", collection="dtc_sae_lesson3_test",
        llm_url="https://example.test", llm_api_key="test", llm_model="test",
        llm_timeout_seconds=1, max_loop=1, dashscope_api_key="test",
        dashscope_embedding_model="test-embedding", dashscope_embedding_dimensions=3,
        batch_size=2, request_interval_seconds=0, retry_attempts=3,
        retry_backoff_seconds=0, checkpoint_path=path,
    )


def chunks(count: int) -> list[Chunk]:
    return [
        Chunk(
            content=TextBlock(text=f"故障码：P{i:04d}"), source="sae.xlsx",
            chunk_index=i, total_chunks=count,
            metadata={"code": f"P{i:04d}", "source_file": "sae.xlsx", "source_row": i + 2},
        ) for i in range(count)
    ]


class CheckpointTest(unittest.TestCase):
    def test_rejects_changed_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            store = CheckpointStore(Path(temp) / "checkpoint.sqlite3")
            first = IndexIdentity("a", "model", 3, "collection", 2)
            store.verify_or_create(first)
            store.mark_completed(0)
            self.assertEqual(store.completed_batches(), {0})
            with self.assertRaisesRegex(RuntimeError, "不一致"):
                store.verify_or_create(IndexIdentity("b", "model", 3, "collection", 2))


class BatchTest(unittest.TestCase):
    def test_batches_cover_each_chunk_once(self):
        grouped = list(service.batches(chunks(5), 2))
        self.assertEqual([len(batch) for _, batch in grouped], [2, 2, 1])
        self.assertEqual([item.chunk_index for _, batch in grouped for item in batch], list(range(5)))

    def test_retry_classification_rejects_authentication_errors(self):
        self.assertFalse(service.is_retryable(RuntimeError("401 invalid api key")))
        self.assertTrue(service.is_retryable(RuntimeError("429 rate limit")))

    def test_extracts_hexadecimal_dtc_code(self):
        self.assertEqual(service.extract_dtc_code("B001A 的含义"), "B001A")


class IndexTest(unittest.IsolatedAsyncioTestCase):
    async def test_retry_then_checkpoint_after_success(self):
        with tempfile.TemporaryDirectory() as temp:
            cfg = settings(Path(temp) / "checkpoint.sqlite3")
            knowledge = SimpleNamespace(insert_document=AsyncMock(side_effect=[TimeoutError(), "ok"]))
            with patch.object(service, "load_sae_chunks", return_value=chunks(2)), patch.object(service, "file_sha256", return_value="hash"), patch.object(service, "build_knowledge_base") as build:
                class Store:
                    async def __aenter__(self): return self
                    async def __aexit__(self, *args): return False
                build.return_value = Store(), knowledge
                result = await service.index_excel(cfg)
            self.assertEqual(result.completed_batches, 1)
            self.assertEqual(knowledge.insert_document.await_count, 2)
            self.assertEqual(CheckpointStore(cfg.checkpoint_path).completed_batches(), {0})


class SearchTest(unittest.IsolatedAsyncioTestCase):
    async def test_dtc_uses_exact_filter_and_preserves_citation(self):
        captured = {}
        hit = SimpleNamespace(
            score=0.9,
            chunk=SimpleNamespace(metadata={"code": "P0302", "source_file": "sae.xlsx", "source_row": 2}),
        )
        class Store:
            async def __aenter__(self): return self
            async def __aexit__(self, *args): return False
        class Knowledge:
            async def search(self, *args, **kwargs):
                captured.update(kwargs)
                return [hit]
        with patch.object(service, "build_knowledge_base", return_value=(Store(), Knowledge())) as build:
            result = await service.search_excel(settings(Path("unused.sqlite3")), "P0302 怎么办？")
        self.assertEqual(build.call_args.args[1], {"code": "P0302"})
        self.assertIsNone(captured["score_threshold"])
        self.assertEqual(result.citations[0].source_row, 2)

    async def test_no_match_skips_model_answer(self):
        with patch.object(service, "search_excel", return_value=service.SearchResult([], "no_match")):
            result = await service.ask_agent(settings(Path("unused.sqlite3")), "虚构故障")
        self.assertEqual(result.status, "no_match")
        self.assertIsNone(result.answer)


if __name__ == "__main__":
    unittest.main()
