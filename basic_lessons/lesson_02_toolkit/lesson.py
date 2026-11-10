"""模块 2：统一调用 Python Tool、MCP Tool 与 Skill。"""

import asyncio
import json

from lesson_app.service import build_demo_toolkit, collect_response_text
from agentscope.message import ToolCallBlock
from agentscope.state import AgentState


async def main() -> None:
    """运行不依赖网络的 Toolkit 演示。"""
    toolkit = build_demo_toolkit()
    state = AgentState()
    calls = (
        ToolCallBlock(
            id="python-1",
            name="lookup_part",
            input=json.dumps({"part_number": "ABC-100"}),
        ),
        ToolCallBlock(
            id="mcp-1",
            name="mcp__catalog__lookup_part",
            input=json.dumps({"part_number": "ABC-100"}),
        ),
        ToolCallBlock(
            id="skill-1",
            name="Skill",
            input=json.dumps({"skill": "part_lookup"}),
        ),
    )
    for call in calls:
        print(f"{call.name}: {await collect_response_text(toolkit, call, state)}")


if __name__ == "__main__":
    asyncio.run(main())
