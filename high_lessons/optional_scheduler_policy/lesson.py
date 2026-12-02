"""Scheduler 与资源授权的最小本地实验。"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Awaitable, Callable

from agentscope.app.access import (
    ResourceAccessPolicyBase,
    ResourceKind,
    ResourcePermission,
    ResourceRef,
)


class SharedResourcePolicy(ResourceAccessPolicyBase):
    def __init__(self, shares: dict[str, list[ResourceRef]]) -> None:
        self._shares = shares

    async def list_accessible(self, viewer_id, kind, storage):
        return [
            ref for ref in self._shares.get(viewer_id, [])
            if ref.owner_id != viewer_id and ref.kind == kind
        ]


@dataclass(frozen=True)
class ScheduleHandle:
    schedule_id: str


class LocalScheduler:
    """模拟 SchedulerManager 的 create/cancel/shutdown 运行时边界。"""

    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task[object]] = {}
        self._counter = 0

    def create(self, callback: Callable[[], Awaitable[object]]) -> ScheduleHandle:
        self._counter += 1
        schedule_id = f"schedule-{self._counter}"
        self._tasks[schedule_id] = asyncio.create_task(callback())
        return ScheduleHandle(schedule_id)

    async def wait(self, handle: ScheduleHandle) -> object:
        task = self._tasks[handle.schedule_id]
        try:
            return await task
        finally:
            self._tasks.pop(handle.schedule_id, None)

    def cancel(self, handle: ScheduleHandle) -> bool:
        task = self._tasks.get(handle.schedule_id)
        if task is None or task.done():
            return False
        task.cancel()
        return True

    async def shutdown(self) -> None:
        for task in self._tasks.values():
            task.cancel()
        await asyncio.gather(*self._tasks.values(), return_exceptions=True)
        self._tasks.clear()
