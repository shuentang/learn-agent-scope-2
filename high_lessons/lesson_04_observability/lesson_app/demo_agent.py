"""产生模型和 Tool span 的离线 Agent，运行时不访问网络。"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel

from agentscope.agent import Agent, InjectionConfig, ReActConfig
from agentscope.credential import CredentialBase
from agentscope.formatter import OpenAIChatFormatter
from agentscope.message import TextBlock, ToolCallBlock
from agentscope.middleware import TracingMiddleware
from agentscope.model import ChatModelBase, ChatResponse
from agentscope.permission import PermissionBehavior, PermissionContext, PermissionDecision
from agentscope.tool import Toolkit, ToolBase, ToolChunk


class ScriptedChatModel(ChatModelBase):
    class Parameters(BaseModel):
        pass

    def __init__(self) -> None:
        super().__init__(
            credential=CredentialBase(), model="lesson04-scripted", parameters=self.Parameters(),
            stream=False, context_size=1000,
        )
        self.formatter = OpenAIChatFormatter()
        self._responses = [
            ChatResponse(content=[ToolCallBlock(
                id="tool-dtc-001", name="lookup_dtc",
                input=json.dumps({"code": "P0302"}),
            )], is_last=True),
            ChatResponse(content=[TextBlock(text="P0302：第 2 缸失火。")], is_last=True),
        ]
        self._index = 0

    async def _call_api(
        self, model_name: str, messages: list, tools: list | None = None,
        tool_choice: Any = None, **kwargs: Any,
    ) -> ChatResponse:
        response = self._responses[self._index]
        self._index += 1
        return response


class LookupDtcTool(ToolBase):
    name: str = "lookup_dtc"
    description: str = "返回课程用 DTC 结论。"
    input_schema: dict[str, Any] = {
        "type": "object", "properties": {"code": {"type": "string"}},
        "required": ["code"],
    }
    is_concurrency_safe: bool = True
    is_read_only: bool = True
    is_external_tool: bool = False
    is_mcp: bool = False

    async def check_permissions(
        self, tool_input: dict[str, Any], context: PermissionContext,
    ) -> PermissionDecision:
        return PermissionDecision(behavior=PermissionBehavior.ALLOW, message="课程读取工具")

    async def __call__(self, code: str, **kwargs: Any) -> ToolChunk:
        return ToolChunk(content=[TextBlock(text=f"{code}：第 2 缸失火")])


def build_demo_agent() -> Agent:
    return Agent(
        name="lesson04-agent", system_prompt="使用 Tool 回答 DTC。",
        model=ScriptedChatModel(), toolkit=Toolkit(tools=[LookupDtcTool()]),
        middlewares=[TracingMiddleware()], react_config=ReActConfig(max_iters=3),
        injection_config=InjectionConfig(inject_runtime_state=False),
    )
