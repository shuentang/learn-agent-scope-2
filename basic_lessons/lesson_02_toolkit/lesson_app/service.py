"""离线 Toolkit 实验的装配与调用辅助函数。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import mcp.types

from agentscope.message import TextBlock, ToolCallBlock
from agentscope.skill import LocalSkillLoader
from agentscope.state import AgentState
from agentscope.tool import FunctionTool, MCPTool, ToolChunk, ToolResponse, Toolkit


def lookup_part(part_number: str) -> dict[str, str]:
    """按零件号查询本地课程目录。

    Args:
        part_number: 要查询的零件号，不能为空。
    """
    if not part_number:
        raise ValueError("part_number 不能为空")
    return {"source": "python", "part_number": part_number, "stock": "in_stock"}


class FakeMCPSession:
    """只用于课程测试的 MCP ClientSession 替身。"""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        **_kwargs: Any,
    ) -> mcp.types.CallToolResult:
        arguments = arguments or {}
        self.calls.append((name, arguments))
        return mcp.types.CallToolResult(
            content=[
                mcp.types.TextContent(
                    type="text",
                    text=f"mcp:{arguments['part_number']}",
                ),
            ],
        )


class FakeMCPClient:
    """满足 Toolkit 消费接口的本地 MCP 客户端，不建立网络连接。"""

    name = "catalog"
    is_stateful = False
    is_connected = False

    def __init__(self, tool: MCPTool) -> None:
        self.tool = tool

    async def list_tools(self) -> list[MCPTool]:
        return [self.tool]


def build_demo_toolkit() -> Toolkit:
    """注册一个 Python Tool、一个经 MCPClient 暴露的 MCP Tool 和一个 Skill。"""
    mcp_definition = mcp.types.Tool(
        name="lookup_part",
        description="从远端目录查询零件。",
        input_schema={
            "type": "object",
            "properties": {"part_number": {"type": "string"}},
            "required": ["part_number"],
        },
    )
    mcp_tool = MCPTool(
        mcp_name="catalog",
        tool=mcp_definition,
        session=FakeMCPSession(),
    )
    skill_root = Path(__file__).parent.parent / "skills"
    return Toolkit(
        tools=[FunctionTool(lookup_part, is_read_only=True)],
        mcps=[FakeMCPClient(mcp_tool)],  # type: ignore[arg-type]
        skills_or_loaders=[LocalSkillLoader(str(skill_root), scan_subdir=True)],
    )


async def collect_response_text(
    toolkit: Toolkit,
    tool_call: ToolCallBlock,
    state: AgentState,
) -> str:
    """消费统一调用流并返回最终响应中的文本。"""
    response: ToolResponse | None = None
    async for item in toolkit.call_tool(tool_call, state):
        if isinstance(item, ToolResponse):
            response = item
    if response is None:
        raise RuntimeError("Toolkit 未返回 ToolResponse")
    return "\n".join(
        block.text for block in response.content if isinstance(block, TextBlock)
    )
