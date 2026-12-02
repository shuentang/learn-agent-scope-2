"""ToolOffloadMiddleware 的可重复教学适配器。"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Awaitable, Callable


@dataclass(frozen=True)
class ToolDescriptor:
    name: str
    is_state_injected: bool = False
    is_external_tool: bool = False


def should_offload(tool: ToolDescriptor) -> bool:
    """对应源码 on_acting 的 guard 条件。"""
    return not (tool.is_state_injected or tool.is_external_tool)


@dataclass(frozen=True)
class OffloadResult:
    task_id: str
    value: str


class LocalOffloadRunner:
    """用 asyncio 模拟 BackgroundTaskManager 的任务生命周期。"""

    def __init__(self) -> None:
        self.tasks: dict[str, asyncio.Task[str]] = {}
        self._counter = 0

    async def run(
        self,
        tool: ToolDescriptor,
        operation: Callable[[], Awaitable[str]],
        timeout: float,
    ) -> str | OffloadResult:
        if not should_offload(tool):
            return await operation()
        task = asyncio.create_task(operation())
        try:
            return await asyncio.wait_for(asyncio.shield(task), timeout)
        except asyncio.TimeoutError:
            self._counter += 1
            task_id = f"bg-{self._counter}"
            self.tasks[task_id] = task
            return OffloadResult(task_id=task_id, value="running in background")

    async def wait(self, task_id: str) -> str:
        task = self.tasks[task_id]
        value = await task
        self.tasks.pop(task_id, None)
        return value

    def cancel(self, task_id: str) -> bool:
        task = self.tasks.get(task_id)
        if task is None:
            return False
        task.cancel()
        return True
