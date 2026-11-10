"""课程使用的本地 Tool。"""

from typing import Any

from agentscope.message import TextBlock
from agentscope.permission import PermissionBehavior, PermissionContext, PermissionDecision
from agentscope.tool import ToolBase, ToolChunk


class ConfirmWeatherTool(ToolBase):
    """要求人工确认的本地天气 Tool。"""

    name: str = "confirm_weather"
    description: str = "查询指定城市的课程演示天气数据。调用前必须获取用户确认。"
    input_schema: dict[str, Any] = {
        "type": "object",
        "properties": {"city": {"type": "string", "description": "城市名"}},
        "required": ["city"],
    }
    is_concurrency_safe: bool = False
    is_read_only: bool = False
    is_external_tool: bool = False
    is_mcp: bool = False

    async def check_permissions(
        self,
        tool_input: dict[str, Any],
        context: PermissionContext,
    ) -> PermissionDecision:
        return PermissionDecision(
            behavior=PermissionBehavior.ASK,
            decision_reason="课程演示要求展示 HITL 确认。",
            message="请确认执行天气查询。",
        )

    async def __call__(self, city: str, **kwargs: Any) -> ToolChunk:
        return ToolChunk(content=[TextBlock(text=f"{city}：25.0°C（课程模拟数据）")])
