"""高级第 2 课：Session 生命周期、并发隔离与 SQLite 持久化实验。"""
from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass
from pathlib import Path
from time import monotonic

from agentscope.app.message_bus import InMemoryMessageBus
from agentscope.app.storage import AsyncSQLAlchemyStorage, SessionConfig
from agentscope.message import AssistantMsg, UserMsg
from agentscope.state import AgentState


@dataclass(frozen=True)
class SessionSnapshot:
    """一次 turn 完成后可安全返回给调用方的持久化快照。"""

    user_id: str
    agent_id: str
    session_id: str
    messages: tuple[str, ...]
    runtime_id: int
    started_at: float
    finished_at: float


class SQLiteSessionLesson:
    """课程实验服务：SQLite 保存 AgentState，进程内消息总线负责串行化。"""

    def __init__(self, database: Path) -> None:
        self.database = database.resolve()
        self.storage = AsyncSQLAlchemyStorage(
            f"sqlite+aiosqlite:///{self.database.as_posix()}",
            create_tables=True,
        )
        self.bus = InMemoryMessageBus()
        self._runtime_sessions: dict[tuple[str, str, str], object] = {}
        self.timeline: list[tuple[str, str, str]] = []

    async def open(self) -> None:
        self.database.parent.mkdir(parents=True, exist_ok=True)
        await self.storage.__aenter__()
        await self.bus.__aenter__()

    async def close(self) -> None:
        await self.bus.aclose()
        await self.storage.aclose()

    @staticmethod
    def _scope(user_id: str, agent_id: str, session_id: str) -> tuple[str, str, str]:
        if not user_id or not agent_id or not session_id:
            raise ValueError("user_id、agent_id 和 session_id 均不能为空")
        return user_id, agent_id, session_id

    @staticmethod
    def _record_id(scope: tuple[str, str, str]) -> str:
        """将调用方 session 名称映射为全局唯一的 AgentScope session id。"""
        raw = "\x00".join(scope).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    async def run_turn(
        self,
        user_id: str,
        agent_id: str,
        session_id: str,
        text: str,
        *,
        hold_seconds: float = 0,
    ) -> SessionSnapshot:
        """追加一轮确定性对话；同一 scope 串行，其他 scope 不互相等待。"""
        if not text.strip():
            raise ValueError("text 不能为空")
        scope = self._scope(user_id, agent_id, session_id)
        record_id = self._record_id(scope)
        lock_key = "lesson-session:" + ":".join(scope)

        async with self.bus.acquire_lock(lock_key):
            started_at = monotonic()
            self.timeline.append(("start", session_id, text))
            if hold_seconds:
                await asyncio.sleep(hold_seconds)

            record = await self.storage.get_session(user_id, agent_id, record_id)
            if record is None:
                state = AgentState(session_id=session_id)
                record = await self.storage.upsert_session(
                    user_id,
                    agent_id,
                    SessionConfig(workspace_id=f"lesson/{record_id}"),
                    state=state,
                    session_id=record_id,
                )

            state = record.state.model_copy(deep=True)
            state.context.append(UserMsg(name=user_id, content=text))
            state.context.append(AssistantMsg(name="lesson-agent", content=f"已保存：{text}"))
            await self.storage.update_session_state(user_id, agent_id, record_id, state)

            runtime = self._runtime_sessions.setdefault(scope, object())
            finished_at = monotonic()
            self.timeline.append(("end", session_id, text))
            return SessionSnapshot(
                user_id=user_id,
                agent_id=agent_id,
                session_id=session_id,
                messages=tuple(message.get_text_content() for message in state.context),
                runtime_id=id(runtime),
                started_at=started_at,
                finished_at=finished_at,
            )

    async def restore(
        self,
        user_id: str,
        agent_id: str,
        session_id: str,
    ) -> SessionSnapshot | None:
        """从 SQLite 恢复可序列化的 AgentState；不重建运行时对象。"""
        scope = self._scope(user_id, agent_id, session_id)
        record = await self.storage.get_session(user_id, agent_id, self._record_id(scope))
        if record is None:
            return None
        runtime = self._runtime_sessions.setdefault(scope, object())
        return SessionSnapshot(
            user_id=user_id,
            agent_id=agent_id,
            session_id=session_id,
            messages=tuple(message.get_text_content() for message in record.state.context),
            runtime_id=id(runtime),
            started_at=0,
            finished_at=0,
        )


async def main() -> None:
    lesson = SQLiteSessionLesson(Path(__file__).parent / "runtime" / "session_lesson.sqlite3")
    await lesson.open()
    try:
        first = await lesson.run_turn("demo-user", "repair-agent", "vehicle-001", "报码 P0302")
        second = await lesson.run_turn("demo-user", "repair-agent", "vehicle-001", "请求下一步")
        print(first.messages)
        print(second.messages)
    finally:
        await lesson.close()


if __name__ == "__main__":
    asyncio.run(main())
