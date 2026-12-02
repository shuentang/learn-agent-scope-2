"""第 4 课 SAE RAG 的离线验证。

不连接 DashScope、Milvus 或真实模型：Excel 用临时工作簿，Embedding/向量库
用替身，Agent 用可脚本化的假实现。真实链路的验收记录见 README。
"""

import asyncio
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from openpyxl import Workbook

from agentscope.event import HintBlockEvent
from agentscope.message import Msg, TextBlock

from lesson_app import service as service_module
from lesson_app.config import Settings
from lesson_app.knowledge import load_sae_chunks
from lesson_app.service import ask_agent, extract_dtc_code, index_excel, search_excel


HEADERS = ["code", "title", "description", "brand", "source_file", "category"]


def make_settings() -> Settings:
    """构造不读取 .env 的课程配置。"""
    return Settings(
        excel_path=Path("unused.xlsx"),
        model_path=Path("unused-model"),
        milvus_uri="http://localhost:19530",
        milvus_token="test-token",
        collection="dtc_sae_test",
        llm_url="https://example.test",
        llm_api_key="test-key",
        llm_model="deepseek-chat",
        llm_timeout_seconds=5.0,
        max_loop=2,
        dashscope_api_key="test-embedding-key",
        dashscope_embedding_model="text-embedding-v4",
        dashscope_embedding_dimensions=1024,
    )


def make_workbook(
    rows: list[list[str]],
    headers: list[str] = HEADERS,
    sheet: str = "codes",
) -> Workbook:
    """在内存中构造单 sheet 工作簿，避免测试写临时文件。"""
    workbook = Workbook()
    active = workbook.active
    active.title = sheet
    active.append(headers)
    for row in rows:
        active.append(row)
    return workbook


class FakeStore:
    """记录生命周期的向量库替身。"""

    def __init__(self) -> None:
        self.entered = False
        self.closed = False

    async def __aenter__(self) -> "FakeStore":
        self.entered = True
        return self

    async def __aexit__(self, *exc_info: object) -> bool:
        self.closed = True
        return False


class FakeKnowledgeBase:
    """按查询返回预置结果的 KnowledgeBase 替身。"""

    def __init__(self, resolver) -> None:
        self._resolver = resolver
        self.queries: list[str] = []
        self.top_k: list[int] = []

    async def search(self, queries: list[str], top_k: int = 3):
        # 让两个并发查询真正交错，验证结果不会串到对方。
        await asyncio.sleep(0)
        self.queries.append(queries[0])
        self.top_k.append(top_k)
        return self._resolver(queries[0], top_k)


def make_result(code: str, title: str, score: float = 0.9, source_row: int = 2):
    """构造 search() 返回值的最小结构。"""
    return SimpleNamespace(
        score=score,
        chunk=SimpleNamespace(
            metadata={"code": code, "source_row": source_row},
            content=SimpleNamespace(
                text=f"故障码：{code}\n标题：{title}\n描述：课程测试数据",
            ),
        ),
    )


class RecordingAgent:
    """记录构造参数并回放事件的 Agent 替身。"""

    instances: list["RecordingAgent"] = []
    emit_final = True

    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs
        RecordingAgent.instances.append(self)

    async def reply_stream(self, msg, yield_final_msg: bool = False):
        yield HintBlockEvent(
            reply_id="reply-1",
            block_id="hint-1",
            hint="故障码：P0302",
        )
        if self.emit_final:
            yield Msg(
                name="assistant",
                role="assistant",
                content=[TextBlock(text="P0302 可能原因：点火线圈故障。")],
            )


class DtcCodeTest(unittest.TestCase):
    def test_extracts_standard_code(self) -> None:
        self.assertEqual(extract_dtc_code("P0302 的可能原因是什么？"), "P0302")
        self.assertEqual(extract_dtc_code("p0302 怎么排查"), "P0302")
        self.assertEqual(extract_dtc_code("C0022 和 P0302 同时出现"), "C0022")

    def test_returns_none_without_standard_code(self) -> None:
        self.assertIsNone(extract_dtc_code("发动机怠速抖动"))
        # 5 位数字不是标准 DTC，不能截断成 P0302。
        self.assertIsNone(extract_dtc_code("P03021"))
        self.assertIsNone(extract_dtc_code(""))


class LoadSaeChunksTest(unittest.TestCase):
    def load(self, workbook: Workbook):
        with patch("openpyxl.load_workbook", return_value=workbook):
            return load_sae_chunks(Path("sae.xlsx"))

    def test_builds_traceable_units(self) -> None:
        chunks = self.load(
            make_workbook(
                [
                    ["P0302", "怠速不稳", "第 2 缸失火", "测试品牌", "sae.xlsx", "点火"],
                    ["C0022", "ABS 故障", "左前轮速传感器", "测试品牌", "sae.xlsx", "制动"],
                ],
            ),
        )

        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0].metadata["code"], "P0302")
        self.assertEqual(chunks[0].metadata["source_row"], 2)
        self.assertEqual(chunks[1].metadata["source_row"], 3)
        self.assertIn("故障码：P0302", chunks[0].content.text)
        self.assertIn("标题：怠速不稳", chunks[0].content.text)
        self.assertEqual(chunks[0].total_chunks, 2)

    def test_rejects_missing_codes_sheet(self) -> None:
        workbook = make_workbook([], sheet="other")
        with self.assertRaisesRegex(ValueError, "codes"):
            self.load(workbook)

    def test_rejects_missing_required_column(self) -> None:
        workbook = make_workbook(
            [["P0302", "怠速不稳", "测试品牌", "sae.xlsx", "点火"]],
            headers=["code", "title", "brand", "source_file", "category"],
        )
        with self.assertRaisesRegex(ValueError, "description"):
            self.load(workbook)

    def test_rejects_empty_code(self) -> None:
        workbook = make_workbook(
            [["", "怠速不稳", "描述", "测试品牌", "sae.xlsx", "点火"]],
        )
        with self.assertRaisesRegex(ValueError, "code 为空"):
            self.load(workbook)

    def test_rejects_duplicate_code(self) -> None:
        workbook = make_workbook(
            [
                ["P0302", "怠速不稳", "描述一", "测试品牌", "sae.xlsx", "点火"],
                ["P0302", "怠速不稳", "描述二", "测试品牌", "sae.xlsx", "点火"],
            ],
        )
        with self.assertRaisesRegex(ValueError, "code 重复"):
            self.load(workbook)


class SearchExcelTest(unittest.IsolatedAsyncioTestCase):
    async def test_dtc_question_uses_exact_metadata_filter(self) -> None:
        captured = {}
        store = FakeStore()

        def fake_build(settings, metadata_filter=None):
            captured["filter"] = metadata_filter
            return store, FakeKnowledgeBase(
                lambda query, top_k: [make_result("P0302", "怠速不稳")],
            )

        with patch.object(
            service_module,
            "build_knowledge_base",
            side_effect=fake_build,
        ):
            rows = await search_excel(make_settings(), "P0302 的可能原因是什么？")

        self.assertEqual(captured["filter"], {"code": "P0302"})
        self.assertEqual(
            rows,
            [{"score": 0.9, "code": "P0302", "title": "怠速不稳", "source_row": 2}],
        )
        self.assertTrue(store.entered)
        self.assertTrue(store.closed)

    async def test_general_question_uses_similarity_path(self) -> None:
        captured = {}

        def fake_build(settings, metadata_filter=None):
            captured["filter"] = metadata_filter
            return FakeStore(), FakeKnowledgeBase(
                lambda query, top_k: [make_result("P0302", "怠速不稳", score=0.82)],
            )

        with patch.object(
            service_module,
            "build_knowledge_base",
            side_effect=fake_build,
        ):
            rows = await search_excel(make_settings(), "发动机抖动可能是什么原因？", top_k=5)

        self.assertIsNone(captured["filter"])
        self.assertEqual(rows[0]["title"], "怠速不稳")
        self.assertEqual(rows[0]["score"], 0.82)


class IndexExcelTest(unittest.IsolatedAsyncioTestCase):
    async def test_uses_non_overlapping_batches_of_one_hundred(self) -> None:
        chunks = [SimpleNamespace(metadata={"code": f"P{i:04d}"}) for i in range(201)]

        class RecordingKnowledgeBase:
            def __init__(self) -> None:
                self.sizes: list[int] = []

            async def insert_document(self, batch, document_id):
                self.sizes.append(len(batch))

        knowledge_base = RecordingKnowledgeBase()
        with (
            patch.object(service_module, "load_sae_chunks", return_value=chunks),
            patch.object(
                service_module,
                "build_knowledge_base",
                return_value=(FakeStore(), knowledge_base),
            ),
        ):
            indexed = await index_excel(make_settings())

        self.assertEqual(indexed, 201)
        self.assertEqual(knowledge_base.sizes, [100, 100, 1])


class AskAgentTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        RecordingAgent.instances.clear()
        RecordingAgent.emit_final = True

    async def test_collects_hint_and_final_answer(self) -> None:
        captured = {}

        def fake_build(settings, metadata_filter=None):
            captured["filter"] = metadata_filter
            return FakeStore(), FakeKnowledgeBase(
                lambda query, top_k: [make_result("P0302", "怠速不稳")],
            )

        with (
            patch.object(
                service_module,
                "build_knowledge_base",
                side_effect=fake_build,
            ),
            patch.object(service_module, "Agent", RecordingAgent),
        ):
            result = await ask_agent(make_settings(), "P0302 的可能原因是什么？")

        agent = RecordingAgent.instances[-1]
        middleware = agent.kwargs["middlewares"][0]
        self.assertEqual(captured["filter"], {"code": "P0302"})
        self.assertEqual(agent.kwargs["model"].model, "deepseek-chat")
        self.assertEqual(middleware._parameters.mode, "static")
        self.assertEqual(middleware._parameters.top_k, 3)
        self.assertIsNone(middleware._parameters.score_threshold)
        self.assertTrue(result.hint_injected)
        self.assertEqual(result.answer, "P0302 可能原因：点火线圈故障。")

    async def test_general_question_keeps_similarity_threshold(self) -> None:
        captured = {}

        def fake_build(settings, metadata_filter=None):
            captured["filter"] = metadata_filter
            return FakeStore(), FakeKnowledgeBase(
                lambda query, top_k: [make_result("P0302", "怠速不稳")],
            )

        with (
            patch.object(
                service_module,
                "build_knowledge_base",
                side_effect=fake_build,
            ),
            patch.object(service_module, "Agent", RecordingAgent),
        ):
            await ask_agent(make_settings(), "发动机抖动可能是什么原因？")

        middleware = RecordingAgent.instances[-1].kwargs["middlewares"][0]
        self.assertIsNone(captured["filter"])
        self.assertEqual(middleware._parameters.score_threshold, 0.65)

    async def test_missing_final_msg_raises(self) -> None:
        RecordingAgent.emit_final = False

        def fake_build(settings, metadata_filter=None):
            return FakeStore(), FakeKnowledgeBase(lambda query, top_k: [])

        with (
            patch.object(
                service_module,
                "build_knowledge_base",
                side_effect=fake_build,
            ),
            patch.object(service_module, "Agent", RecordingAgent),
        ):
            with self.assertRaisesRegex(RuntimeError, "最终 Msg"):
                await ask_agent(make_settings(), "P0302 的可能原因是什么？")


class ConcurrentSearchTest(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_queries_keep_results_isolated(self) -> None:
        def resolver(query: str, top_k: int):
            if "P0302" in query.upper():
                return [make_result("P0302", "怠速不稳")]
            return [make_result("C0022", "ABS 故障")]

        def fake_build(settings, metadata_filter=None):
            return FakeStore(), FakeKnowledgeBase(resolver)

        with patch.object(
            service_module,
            "build_knowledge_base",
            side_effect=fake_build,
        ):
            first, second = await asyncio.gather(
                search_excel(make_settings(), "P0302 的可能原因是什么？"),
                search_excel(make_settings(), "C0022 是什么故障？"),
            )

        self.assertEqual([row["code"] for row in first], ["P0302"])
        self.assertEqual([row["code"] for row in second], ["C0022"])


if __name__ == "__main__":
    unittest.main()
