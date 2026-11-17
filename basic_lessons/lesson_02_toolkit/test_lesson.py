"""模块 2 的真实 MCP discovery、场景映射、异常与并发测试。"""

import asyncio
import json
from unittest import IsolatedAsyncioTestCase

from agentscope.message import ToolCallBlock
from agentscope.state import AgentState
from agentscope.tool import ToolResponse

from lesson_app.service import build_http_mcp_client, close_demo_toolkit, collect_response_text, open_demo_toolkit, run_scenario


class ToolkitLessonTest(IsolatedAsyncioTestCase):
    """每个用例启动独立 stdio MCP Server，不依赖外网或模型。"""

    async def asyncSetUp(self) -> None:
        self.toolkit, self.mcp_client = await open_demo_toolkit()

    async def asyncTearDown(self) -> None:
        await close_demo_toolkit(self.mcp_client)

    async def test_discovers_python_mcp_and_skill_viewer(self) -> None:
        schemas = await self.toolkit.get_tool_schemas()
        names = {schema["function"]["name"] for schema in schemas}
        self.assertSetEqual(names, {"normalize_vin", "mcp__vehicle_service__query_dtc", "mcp__vehicle_service__search_parts", "mcp__vehicle_service__query_order", "Skill"})
        result = await collect_response_text(
            self.toolkit,
            ToolCallBlock(id="python-vin", name="normalize_vin", input=json.dumps({"vin": "1hgcm82633a004352"})),
            AgentState(),
        )
        self.assertIn('"source": "python"', result)
        self.assertIn('"vin": "1HGCM82633A004352"', result)

    async def test_runs_three_skill_scenarios_against_discovered_mcp_tools(self) -> None:
        diagnosis_skill, diagnosis = await run_scenario(self.toolkit, "diagnosis", "P0302", AgentState())
        parts_skill, parts = await run_scenario(self.toolkit, "parts", "点火线圈", AgentState())
        aftersales_skill, aftersales = await run_scenario(self.toolkit, "aftersales", "A10086", AgentState())
        self.assertIn("汽车诊断", diagnosis_skill)
        self.assertIn("P0302", diagnosis)
        self.assertIn("汽车配件", parts_skill)
        self.assertIn("点火线圈", parts)
        self.assertIn("售后", aftersales_skill)
        self.assertIn("A10086", aftersales)

    async def test_returns_error_response_and_rejects_unknown_scenario(self) -> None:
        response = None
        async for item in self.toolkit.call_tool(ToolCallBlock(id="missing", name="does_not_exist", input="{}"), AgentState()):
            if isinstance(item, ToolResponse):
                response = item
        assert response is not None
        self.assertEqual(response.state, "error")
        self.assertIn("ToolNotFoundError", response.content[0].text)
        with self.assertRaisesRegex(ValueError, "未知场景"):
            await run_scenario(self.toolkit, "unknown", "x", AgentState())

    async def test_concurrent_scenarios_keep_results_isolated(self) -> None:
        results = await asyncio.gather(
            run_scenario(self.toolkit, "diagnosis", "P0302", AgentState()),
            run_scenario(self.toolkit, "aftersales", "B20001", AgentState()),
        )
        self.assertIn("P0302", results[0][1])
        self.assertNotIn("B20001", results[0][1])
        self.assertIn("B20001", results[1][1])
        self.assertNotIn("P0302", results[1][1])

    async def test_http_client_is_configured_without_connecting_to_network(self) -> None:
        client = build_http_mcp_client("https://example.invalid/mcp", timeout=7.5)
        self.assertFalse(client.is_stateful)
        self.assertEqual(client.mcp_config.url, "https://example.invalid/mcp")
        self.assertEqual(client.mcp_config.timeout, 7.5)
