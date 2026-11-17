"""多场景 Skill 与真实 MCP Tool 的 Toolkit 课程实验。"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

from agentscope.mcp import HttpMCPConfig, MCPClient, StdioMCPConfig
from agentscope.message import Msg, TextBlock, ToolCallBlock, UserMsg
from agentscope.event import ToolCallStartEvent
from agentscope.skill import LocalSkillLoader
from agentscope.state import AgentState
from agentscope.tool import FunctionTool, ToolResponse, Toolkit

from .config import DeepSeekSettings
from .model_factory import build_deepseek_toolkit_agent


@dataclass(frozen=True)
class Scenario:
    """一个 Skill 与其允许调用的 MCP Tool 的显式映射。"""

    skill: str
    tool_name: str
    input_key: str


SCENARIOS = {
    "diagnosis": Scenario("automotive-diagnosis", "mcp__vehicle_service__query_dtc", "code"),
    "parts": Scenario("parts-recommendation", "mcp__vehicle_service__search_parts", "keyword"),
    "aftersales": Scenario("aftersales", "mcp__vehicle_service__query_order", "order_id"),
}


@dataclass(frozen=True)
class DeepSeekDemoResult:
    """真实模型执行的可审计结果。"""

    answer: str
    event_types: tuple[str, ...]
    tool_names: tuple[str, ...]


def normalize_vin(vin: str) -> dict[str, str]:
    """标准化车辆 VIN，用于展示 Python Tool 与 MCP Tool 的并列注册。"""
    value = vin.strip().upper()
    if len(value) != 17:
        raise ValueError("VIN 必须为 17 位")
    return {"vin": value, "source": "python"}


def build_http_mcp_client(url: str, timeout: float = 10.0) -> MCPClient:
    """创建远程 Streamable HTTP MCP 的惰性客户端，不在此处建立连接。"""
    return MCPClient(
        name="remote_vehicle_service",
        is_stateful=False,
        mcp_config=HttpMCPConfig(url=url, timeout=timeout),
        execution_timeout=timeout,
    )


async def open_demo_toolkit() -> tuple[Toolkit, MCPClient]:
    """启动本地 stdio MCP Server，发现 Tool 后注册到 Toolkit。"""
    lesson_root = Path(__file__).parent.parent
    mcp_client = MCPClient(
        name="vehicle_service",
        is_stateful=True,
        mcp_config=StdioMCPConfig(
            command=sys.executable,
            args=[str(lesson_root / "mcp_server.py")],
            cwd=str(lesson_root),
        ),
        execution_timeout=5.0,
    )
    await mcp_client.connect()
    toolkit = Toolkit(
        tools=[FunctionTool(normalize_vin, is_read_only=True)],
        mcps=[mcp_client],
        skills_or_loaders=[LocalSkillLoader(str(lesson_root / "skills"), scan_subdir=True)],
    )
    return toolkit, mcp_client


async def close_demo_toolkit(mcp_client: MCPClient) -> None:
    """关闭 stateful stdio MCP 连接与其子进程。"""
    await mcp_client.close()


async def collect_response_text(toolkit: Toolkit, tool_call: ToolCallBlock, state: AgentState) -> str:
    """消费统一调用流并返回最终响应中的文本。"""
    response: ToolResponse | None = None
    async for item in toolkit.call_tool(tool_call, state):
        if isinstance(item, ToolResponse):
            response = item
    if response is None:
        raise RuntimeError("Toolkit 未返回 ToolResponse")
    return "\n".join(block.text for block in response.content if isinstance(block, TextBlock))


async def run_scenario(toolkit: Toolkit, scenario_name: str, value: str, state: AgentState) -> tuple[str, str]:
    """读取场景 Skill 后，只调用该场景白名单中的 MCP Tool。"""
    scenario = SCENARIOS.get(scenario_name)
    if scenario is None:
        raise ValueError(f"未知场景：{scenario_name}")
    skill_text = await collect_response_text(
        toolkit,
        ToolCallBlock(id=f"skill-{scenario_name}", name="Skill", input=json.dumps({"skill": scenario.skill})),
        state,
    )
    tool_text = await collect_response_text(
        toolkit,
        ToolCallBlock(
            id=f"tool-{scenario_name}",
            name=scenario.tool_name,
            input=json.dumps({scenario.input_key: value}, ensure_ascii=False),
        ),
        state,
    )
    return skill_text, tool_text


async def run_deepseek_toolkit_demo(question: str, settings: DeepSeekSettings) -> DeepSeekDemoResult:
    """通过 Agent.reply_stream 让真实模型决定 Skill 与 Tool 调用。"""
    toolkit, mcp_client = await open_demo_toolkit()
    try:
        agent = build_deepseek_toolkit_agent(settings, toolkit)
        event_types: list[str] = []
        tool_names: list[str] = []
        final_msg: Msg | None = None
        async for event in agent.reply_stream(
            UserMsg(name="user", content=question),
            yield_final_msg=True,
        ):
            event_types.append(event.__class__.__name__)
            if isinstance(event, ToolCallStartEvent):
                tool_names.append(event.tool_call_name)
            if isinstance(event, Msg):
                final_msg = event
        if final_msg is None:
            raise RuntimeError("reply_stream 未返回最终 Msg")
        return DeepSeekDemoResult(
            answer=final_msg.get_text_content(),
            event_types=tuple(event_types),
            tool_names=tuple(tool_names),
        )
    finally:
        await close_demo_toolkit(mcp_client)
