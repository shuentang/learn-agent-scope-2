"""用于观察 Hook 顺序与执行输入的 Middleware。"""

from collections.abc import AsyncGenerator, Callable
from dataclasses import dataclass
from typing import Any

from agentscope.middleware import MiddlewareBase
from agentscope.message import SystemMsg


@dataclass(frozen=True)
class VehicleContext:
    """一次诊断请求关联的车辆上下文。"""

    make: str
    model: str
    year: int
    engine: str

    def as_prompt(self) -> str:
        """生成提供给模型的、不可覆盖的车辆事实。"""
        return (
            "<vehicle-context>\n"
            f"品牌：{self.make}\n"
            f"车型：{self.model}\n"
            f"年款：{self.year}\n"
            f"发动机：{self.engine}\n"
            "以上车辆信息来自运行时上下文；诊断建议必须与其一致。\n"
            "</vehicle-context>"
        )


class VehicleContextMiddleware(MiddlewareBase):
    """在每次模型调用前临时注入车辆上下文。"""

    def __init__(self, vehicle: VehicleContext) -> None:
        self.vehicle = vehicle

    async def on_model_call(
        self,
        agent: Any,
        input_kwargs: dict,
        next_handler: Callable[..., Any],
    ) -> Any:
        messages = list(input_kwargs["messages"])
        vehicle_message = SystemMsg(
            name="vehicle_context",
            content=self.vehicle.as_prompt(),
        )
        # 保留原始 system prompt 的优先级，车辆事实紧随其后。
        insert_at = 1 if messages and messages[0].role == "system" else 0
        messages.insert(insert_at, vehicle_message)
        return await next_handler(messages=messages)


class TraceMiddleware(MiddlewareBase):
    """记录 reply、reasoning 和 acting 的进入、退出顺序。"""

    def __init__(self, trace: list[str]) -> None:
        self.trace = trace

    async def on_reply(self, agent: Any, input_kwargs: dict, next_handler: Callable[..., AsyncGenerator]) -> AsyncGenerator:
        self.trace.append("reply:before")
        async for item in next_handler():
            yield item
        self.trace.append("reply:after")

    async def on_reasoning(self, agent: Any, input_kwargs: dict, next_handler: Callable[..., AsyncGenerator]) -> AsyncGenerator:
        self.trace.append("reasoning:before")
        async for item in next_handler():
            yield item
        self.trace.append("reasoning:after")

    async def on_acting(self, agent: Any, input_kwargs: dict, next_handler: Callable[..., AsyncGenerator]) -> AsyncGenerator:
        self.trace.append(f"acting:before:{input_kwargs['tool_call'].name}")
        async for item in next_handler():
            yield item
        self.trace.append(f"acting:after:{input_kwargs['tool_call'].name}")
