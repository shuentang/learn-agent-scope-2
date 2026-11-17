"""模块 1 的配置、真实模型装配和 HITL Tool 测试。"""

import asyncio
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest import IsolatedAsyncioTestCase

from pydantic import BaseModel

from agentscope.agent import Agent, InjectionConfig, ReActConfig
from agentscope.credential import CredentialBase
from agentscope.event import (
    ConfirmResult,
    RequireUserConfirmEvent,
    UserConfirmResultEvent,
)
from agentscope.formatter import OpenAIChatFormatter
from agentscope.message import (
    TextBlock,
    ToolCallBlock,
    ToolCallState,
    ToolResultState,
    UserMsg,
)
from agentscope.model import ChatModelBase, ChatResponse
from agentscope.permission import PermissionBehavior, PermissionContext
from agentscope.tool import Toolkit, ToolChunk

from lesson_app.config import DeepSeekSettings, load_env_file
from lesson_app.model_factory import build_deepseek_agent
from lesson_app.schemas import WeatherReport
from lesson_app.service import _collect_events
from lesson_app.tools import ConfirmWeatherTool


class ScriptedChatModel(ChatModelBase):
    """按脚本依次返回 ChatResponse 的本地模型，避免测试访问网络。"""

    class Parameters(BaseModel):
        """该模型没有额外参数。"""

    def __init__(self, responses: list[ChatResponse]) -> None:
        super().__init__(
            credential=CredentialBase(),
            model="scripted-model",
            parameters=self.Parameters(),
            stream=False,
            context_size=1000,
        )
        # Agent 处理输入消息时会读取 formatter 支持的媒体类型
        self.formatter = OpenAIChatFormatter()
        self._responses = list(responses)
        self.call_count = 0

    async def _call_api(
        self,
        model_name: str,
        messages: list,
        tools: list | None = None,
        tool_choice: Any = None,
        **kwargs: Any,
    ) -> ChatResponse:
        """返回脚本中的下一条响应，并记录调用次数。"""
        response = self._responses[self.call_count]
        self.call_count += 1
        return response


class TrackingConfirmWeatherTool(ConfirmWeatherTool):
    """记录真实执行次数的 ConfirmWeatherTool。"""

    def __init__(self) -> None:
        super().__init__()
        self.execution_count = 0

    async def __call__(self, city: str, **kwargs: Any) -> ToolChunk:
        self.execution_count += 1
        return await super().__call__(city=city, **kwargs)


def _tool_call_response(
    tool_call_id: str = "call-weather-1",
    city: str = "Hangzhou",
) -> ChatResponse:
    """构造模型发起 confirm_weather 调用的响应。"""
    return ChatResponse(
        content=[
            ToolCallBlock(
                id=tool_call_id,
                name="confirm_weather",
                input=json.dumps({"city": city}, ensure_ascii=False),
            ),
        ],
        is_last=True,
    )


def _text_response(text: str) -> ChatResponse:
    """构造模型直接返回文本的响应。"""
    return ChatResponse(content=[TextBlock(text=text)], is_last=True)


def _build_scripted_agent(
    model: ChatModelBase,
    tool: ConfirmWeatherTool,
) -> Agent:
    """用脚本模型和指定 Tool 构造离线 Agent。"""
    return Agent(
        name="scripted-agent",
        system_prompt="离线 HITL 测试 Agent。",
        model=model,
        toolkit=Toolkit(tools=[tool]),
        react_config=ReActConfig(max_iters=3),
        injection_config=InjectionConfig(inject_runtime_state=False),
    )


def _first_confirmation(events: list) -> RequireUserConfirmEvent:
    """取出事件流中的确认请求，没有则让测试直接失败。"""
    return next(
        event for event in events if isinstance(event, RequireUserConfirmEvent)
    )


def _confirm(event: RequireUserConfirmEvent, confirmed: bool) -> UserConfirmResultEvent:
    """把确认请求包装成用户提交的确认结果。"""
    return UserConfirmResultEvent(
        reply_id=event.reply_id,
        confirm_results=[
            ConfirmResult(confirmed=confirmed, tool_call=tool_call)
            for tool_call in event.tool_calls
        ],
    )


class ReActAgentLessonTest(IsolatedAsyncioTestCase):
    """不调用网络的课程测试。"""

    async def test_settings_reads_required_deepseek_fields(self) -> None:
        with TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / "lesson.env"
            env_path.write_text(
                "LLM_URL=https://example.test\n"
                "LLM_API_KEY=test-key\n"
                "LLM_MODEL=deepseek-chat\n"
                "LLM_TIMEOUT_SECONDS=10\n"
                "AGENT_MAX_LOOP=3\n",
                encoding="utf-8",
            )
            keys = (
                "LLM_URL",
                "LLM_API_KEY",
                "LLM_MODEL",
                "LLM_TIMEOUT_SECONDS",
                "AGENT_MAX_LOOP",
            )
            previous = {key: os.environ.pop(key, None) for key in keys}
            try:
                settings = DeepSeekSettings.from_env(env_path)
            finally:
                for key, value in previous.items():
                    if value is not None:
                        os.environ[key] = value
                    else:
                        os.environ.pop(key, None)
            self.assertEqual(settings.model, "deepseek-chat")
            self.assertEqual(settings.max_loop, 3)

    async def test_process_environment_has_priority_over_env_file(self) -> None:
        with TemporaryDirectory() as temp_dir:
            env_path = Path(temp_dir) / "lesson.env"
            env_path.write_text("LESSON_TEST_VALUE=file-value\n", encoding="utf-8")
            os.environ["LESSON_TEST_VALUE"] = "process-value"
            self.addCleanup(os.environ.pop, "LESSON_TEST_VALUE", None)
            load_env_file(env_path)
            self.assertEqual(os.environ["LESSON_TEST_VALUE"], "process-value")

    async def test_hitl_tool_requests_confirmation(self) -> None:
        tool = ConfirmWeatherTool()
        decision = await tool.check_permissions({}, PermissionContext())
        self.assertEqual(decision.behavior, PermissionBehavior.ASK)
        self.assertFalse(tool.is_read_only)

    async def test_real_agent_uses_deepseek_model_and_toolkit(self) -> None:
        settings = DeepSeekSettings(
            base_url="https://example.test",
            api_key="test-key",
            model="deepseek-chat",
            timeout_seconds=10,
            max_loop=3,
            log_level="INFO",
        )
        agent = build_deepseek_agent(settings, with_weather_tool=True)
        self.assertEqual(agent.model.model, "deepseek-chat")
        self.assertIsNotNone(await agent.toolkit.get_tool("confirm_weather"))

    async def test_weather_report_validates_structured_output(self) -> None:
        report = WeatherReport.model_validate(
            {"city": "Hangzhou", "temperature_celsius": 25.0, "source": "课程模拟数据"},
        )
        self.assertEqual(report.temperature_celsius, 25.0)

    async def test_parallel_agent_construction_is_isolated(self) -> None:
        settings = DeepSeekSettings(
            base_url="https://example.test",
            api_key="test-key",
            model="deepseek-chat",
            timeout_seconds=10,
            max_loop=3,
            log_level="INFO",
        )
        first, second = await asyncio.gather(
            asyncio.to_thread(build_deepseek_agent, settings, with_weather_tool=False),
            asyncio.to_thread(build_deepseek_agent, settings, with_weather_tool=False),
        )
        self.assertIsNot(first, second)
        self.assertIsNot(first.state, second.state)

    async def test_react_confirmation_parks_before_tool_execution(self) -> None:
        """正常路径：模型发起 Tool Call 后停驻在 ASKING，Tool 尚未执行。"""
        tool = TrackingConfirmWeatherTool()
        model = ScriptedChatModel(
            [_tool_call_response(), _text_response("不应到达的最终回复")],
        )
        agent = _build_scripted_agent(model, tool)

        first_events = await _collect_events(
            agent.reply_stream(
                UserMsg(name="user", content="请查询 Hangzhou 的天气。"),
            ),
        )

        event_types = [event.type for event in first_events]
        self.assertIn("REQUIRE_USER_CONFIRM", event_types)
        # 工具尚未执行，所以第一段事件里不应出现 Tool 结果结束事件
        self.assertNotIn("TOOL_RESULT_END", event_types)

        confirmation = _first_confirmation(first_events)
        self.assertEqual(confirmation.reply_id, agent.state.reply_id)

        tool_calls = agent.state.context[-1].get_content_blocks("tool_call")
        self.assertEqual(len(tool_calls), 1)
        self.assertEqual(tool_calls[0].id, confirmation.tool_calls[0].id)
        self.assertEqual(tool_calls[0].state, ToolCallState.ASKING)
        self.assertEqual(
            agent.state.context[-1].get_content_blocks("tool_result"),
            [],
        )
        self.assertEqual(tool.execution_count, 0)
        self.assertEqual(model.call_count, 1)

    async def test_react_confirmation_resumes_and_executes_tool(self) -> None:
        """正常路径：确认后同一个 reply 继续执行 Tool 并生成最终回复。"""
        tool = TrackingConfirmWeatherTool()
        model = ScriptedChatModel(
            [
                _tool_call_response(),
                _text_response("Hangzhou：25.0°C（课程模拟数据）"),
            ],
        )
        agent = _build_scripted_agent(model, tool)
        first_events = await _collect_events(
            agent.reply_stream(
                UserMsg(name="user", content="请查询 Hangzhou 的天气。"),
            ),
        )
        confirmation = _first_confirmation(first_events)

        result = await agent.reply(_confirm(confirmation, confirmed=True))

        self.assertEqual(agent.state.reply_id, confirmation.reply_id)
        self.assertEqual(tool.execution_count, 1)
        self.assertEqual(model.call_count, 2)
        self.assertIn("25.0", result.get_text_content())

        tool_results = agent.state.context[-1].get_content_blocks("tool_result")
        self.assertEqual(len(tool_results), 1)
        self.assertEqual(tool_results[0].state, ToolResultState.SUCCESS)

    async def test_react_denied_confirmation_skips_tool_execution(self) -> None:
        """异常路径：用户拒绝确认时 Tool 不执行，模型收到 DENIED 结果后继续回复。"""
        tool = TrackingConfirmWeatherTool()
        model = ScriptedChatModel(
            [
                _tool_call_response(),
                _text_response("已按用户要求取消天气查询。"),
            ],
        )
        agent = _build_scripted_agent(model, tool)
        first_events = await _collect_events(
            agent.reply_stream(
                UserMsg(name="user", content="请查询 Hangzhou 的天气。"),
            ),
        )
        confirmation = _first_confirmation(first_events)

        result = await agent.reply(_confirm(confirmation, confirmed=False))

        self.assertEqual(tool.execution_count, 0)
        self.assertEqual(model.call_count, 2)
        self.assertIn("取消", result.get_text_content())

        tool_results = agent.state.context[-1].get_content_blocks("tool_result")
        self.assertEqual(len(tool_results), 1)
        self.assertEqual(tool_results[0].state, ToolResultState.DENIED)

    async def test_wrong_tool_call_id_is_rejected(self) -> None:
        """异常路径：确认结果的 tool_call id 与挂起调用不匹配时直接报错。"""
        tool = TrackingConfirmWeatherTool()
        model = ScriptedChatModel([_tool_call_response(), _text_response("不会到达")])
        agent = _build_scripted_agent(model, tool)
        first_events = await _collect_events(
            agent.reply_stream(
                UserMsg(name="user", content="请查询 Hangzhou 的天气。"),
            ),
        )
        confirmation = _first_confirmation(first_events)

        with self.assertRaises(ValueError):
            await agent.reply(
                UserConfirmResultEvent(
                    reply_id=confirmation.reply_id,
                    confirm_results=[
                        ConfirmResult(
                            confirmed=True,
                            tool_call=ToolCallBlock(
                                id="not-a-parked-call",
                                name="confirm_weather",
                                input='{"city": "Hangzhou"}',
                            ),
                        ),
                    ],
                ),
            )

        self.assertEqual(tool.execution_count, 0)
        self.assertEqual(model.call_count, 1)

    async def test_concurrent_agents_keep_confirmation_state_isolated(self) -> None:
        """并发路径：多个 Agent 同时停驻和恢复时，状态与 Tool 调用互不干扰。"""

        def build(city: str) -> tuple[Agent, TrackingConfirmWeatherTool, ScriptedChatModel]:
            tool = TrackingConfirmWeatherTool()
            model = ScriptedChatModel(
                [
                    _tool_call_response(
                        tool_call_id=f"call-{city}",
                        city=city,
                    ),
                    _text_response(f"{city} 查询完成"),
                ],
            )
            return _build_scripted_agent(model, tool), tool, model

        agent_a, tool_a, model_a = build("Hangzhou")
        agent_b, tool_b, model_b = build("Chengdu")

        events_a, events_b = await asyncio.gather(
            _collect_events(
                agent_a.reply_stream(
                    UserMsg(name="user", content="请查询 Hangzhou 的天气。"),
                ),
            ),
            _collect_events(
                agent_b.reply_stream(
                    UserMsg(name="user", content="请查询 Chengdu 的天气。"),
                ),
            ),
        )
        confirmation_a = _first_confirmation(events_a)
        confirmation_b = _first_confirmation(events_b)
        self.assertNotEqual(confirmation_a.reply_id, confirmation_b.reply_id)

        result_a, result_b = await asyncio.gather(
            agent_a.reply(_confirm(confirmation_a, confirmed=True)),
            agent_b.reply(_confirm(confirmation_b, confirmed=True)),
        )

        self.assertEqual(tool_a.execution_count, 1)
        self.assertEqual(tool_b.execution_count, 1)
        self.assertEqual(model_a.call_count, 2)
        self.assertEqual(model_b.call_count, 2)
        self.assertIn("Hangzhou", result_a.get_text_content())
        self.assertIn("Chengdu", result_b.get_text_content())
