"""模块 2 的 Toolkit 注册、调用、错误与并发测试。"""

import asyncio
import json
from unittest import IsolatedAsyncioTestCase

from agentscope.message import ToolCallBlock
from agentscope.state import AgentState
from agentscope.tool import ToolResponse

from lesson_app.service import build_demo_toolkit, collect_response_text


class ToolkitLessonTest(IsolatedAsyncioTestCase):
    """所有测试使用本地 Python 函数、fake MCP session 与本地 Skill。"""

    async def asyncSetUp(self) -> None:
        self.toolkit = build_demo_toolkit()
        self.state = AgentState()

    async def test_registers_python_mcp_and_skill_viewer(self) -> None:
        schemas = await self.toolkit.get_tool_schemas()
        names = {schema["function"]["name"] for schema in schemas}
        self.assertSetEqual(
            names,
            {"lookup_part", "mcp__catalog__lookup_part", "Skill"},
        )

        python_result = await collect_response_text(
            self.toolkit,
            ToolCallBlock(
                id="python-1",
                name="lookup_part",
                input=json.dumps({"part_number": "ABC-100"}),
            ),
            self.state,
        )
        mcp_result = await collect_response_text(
            self.toolkit,
            ToolCallBlock(
                id="mcp-1",
                name="mcp__catalog__lookup_part",
                input=json.dumps({"part_number": "ABC-100"}),
            ),
            self.state,
        )
        skill_result = await collect_response_text(
            self.toolkit,
            ToolCallBlock(
                id="skill-1",
                name="Skill",
                input=json.dumps({"skill": "part_lookup"}),
            ),
            self.state,
        )

        self.assertIn('"source": "python"', python_result)
        self.assertEqual(mcp_result, "mcp:ABC-100")
        self.assertIn("零件查询", skill_result)

    async def test_converts_tool_and_lookup_failures_to_error_response(self) -> None:
        async def response_for(call: ToolCallBlock) -> ToolResponse:
            response = None
            async for item in self.toolkit.call_tool(call, self.state):
                if isinstance(item, ToolResponse):
                    response = item
            assert response is not None
            return response

        python_failure = await response_for(
            ToolCallBlock(
                id="bad-python",
                name="lookup_part",
                input=json.dumps({"part_number": ""}),
            ),
        )
        missing_failure = await response_for(
            ToolCallBlock(id="missing", name="does_not_exist", input="{}"),
        )

        self.assertEqual(python_failure.state, "error")
        self.assertIn("part_number 不能为空", python_failure.content[0].text)
        self.assertEqual(missing_failure.state, "error")
        self.assertIn("ToolNotFoundError", missing_failure.content[0].text)

    async def test_concurrent_mcp_calls_keep_call_ids_and_results_isolated(self) -> None:
        async def call(part_number: str) -> tuple[str, str]:
            tool_call = ToolCallBlock(
                id=f"mcp-{part_number}",
                name="mcp__catalog__lookup_part",
                input=json.dumps({"part_number": part_number}),
            )
            text = await collect_response_text(self.toolkit, tool_call, AgentState())
            return tool_call.id, text

        results = await asyncio.gather(call("AAA-1"), call("BBB-2"))
        self.assertEqual(
            set(results),
            {("mcp-AAA-1", "mcp:AAA-1"), ("mcp-BBB-2", "mcp:BBB-2")},
        )
