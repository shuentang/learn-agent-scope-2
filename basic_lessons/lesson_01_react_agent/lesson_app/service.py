"""将真实模型与 ReAct、结构化输出和 HITL 场景连接起来。"""

import logging
from collections.abc import AsyncGenerator

from agentscope.event import (
    AgentEvent,
    ConfirmResult,
    RequireUserConfirmEvent,
    TextBlockDeltaEvent,
    UserConfirmResultEvent,
    UserInterruptEvent,
)
from agentscope.message import UserMsg

from .config import DeepSeekSettings
from .model_factory import build_deepseek_agent
from .schemas import LiveRunResult, WeatherReport


logger = logging.getLogger(__name__)


async def _collect_events(stream: AsyncGenerator[AgentEvent, None]) -> list[AgentEvent]:
    """消费 reply_stream 并记录可关联的事件元数据。"""
    events: list[AgentEvent] = []
    async for event in stream:
        events.append(event)
        if not event.type.endswith("DELTA"):
            logger.info(
                "event=%s reply_id=%s tool_call_id=%s",
                event.type,
                getattr(event, "reply_id", "-"),
                getattr(event, "tool_call_id", "-"),
            )
    return events


def _text(events: list[AgentEvent]) -> str:
    return "".join(event.delta for event in events if isinstance(event, TextBlockDeltaEvent))


def _event_types(events: list[AgentEvent]) -> list[str]:
    """保留事件首次出现的顺序，避免输出每个流式 delta。"""
    return list(dict.fromkeys(event.type for event in events))


class LessonService:
    """真实模型课程场景。"""

    def __init__(self, settings: DeepSeekSettings) -> None:
        self.settings = settings

    async def react_with_confirmation(self, city: str) -> LiveRunResult:
        """真实模型接收 Msg，通过 reply_stream 停驻，再用 reply 恢复。"""
        agent = build_deepseek_agent(self.settings, with_weather_tool=True)
        first_events = await _collect_events(
            agent.reply_stream(
                UserMsg(name="user", content=f"请查询 {city} 的天气。必须调用 confirm_weather。"),
            ),
        )
        confirmation = next(
            (
                event
                for event in first_events
                if isinstance(event, RequireUserConfirmEvent)
            ),
            None,
        )
        if confirmation is None:
            raise RuntimeError("模型没有请求 confirm_weather，无法演示 HITL 恢复。")

        result = await agent.reply(
            UserConfirmResultEvent(
                reply_id=agent.state.reply_id,
                confirm_results=[
                    ConfirmResult(confirmed=True, tool_call=tool_call)
                    for tool_call in confirmation.tool_calls
                ],
            ),
        )
        return LiveRunResult(
            scenario="react-confirmation",
            reply_id=agent.state.reply_id,
            text=result.get_text_content(),
            event_types=_event_types(first_events),
        )

    async def structured_output(self, city: str) -> WeatherReport:
        """真实模型通过 Agent.reply 的 structured_schema 返回 Pydantic 数据。"""
        agent = build_deepseek_agent(self.settings, with_weather_tool=False)
        result = await agent.reply(
            UserMsg(
                name="user",
                content=(
                    f"生成 {city} 的演示天气结构化数据，温度使用 25.0，"
                    "source 填课程模拟数据。"
                ),
            ),
            structured_schema=WeatherReport,
        )
        return WeatherReport.model_validate(result.structured_output)

    async def interrupt_parked_reply(self, city: str) -> LiveRunResult:
        """真实模型停驻在 HITL 后，通过 UserInterruptEvent 结束回复。"""
        agent = build_deepseek_agent(self.settings, with_weather_tool=True)
        first_events = await _collect_events(
            agent.reply_stream(
                UserMsg(name="user", content=f"请查询 {city} 的天气。必须调用 confirm_weather。"),
            ),
        )
        if not any(isinstance(event, RequireUserConfirmEvent) for event in first_events):
            raise RuntimeError("模型没有请求 confirm_weather，无法演示中断。")
        interrupt_events = await _collect_events(
            agent.reply_stream(UserInterruptEvent(reply_id=agent.state.reply_id)),
        )
        return LiveRunResult(
            scenario="interrupt",
            reply_id=agent.state.reply_id,
            text=_text(interrupt_events),
            event_types=_event_types([*first_events, *interrupt_events]),
        )
