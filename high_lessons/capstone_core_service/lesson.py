"""FastAPI + Session + Workspace + SSE 的最小综合实验。"""

from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse



def manager_workspace_path(base_dir: str | Path, workspace_id: str) -> Path:
    root = Path(base_dir).resolve()
    path = (root / workspace_id).resolve()
    if root not in path.parents:
        raise ValueError("workspace_id escapes the workspace base directory")
    return path


@dataclass
class SessionRecord:
    user_id: str
    session_id: str
    context: list[str] = field(default_factory=list)


class SessionStore:
    def __init__(self) -> None:
        self.records: dict[tuple[str, str], SessionRecord] = {}
        self._locks: defaultdict[tuple[str, str], asyncio.Lock] = defaultdict(asyncio.Lock)

    async def run_serialized(self, user_id: str, session_id: str, turn):
        key = (user_id, session_id)
        async with self._locks[key]:
            record = self.records.setdefault(key, SessionRecord(user_id, session_id))
            return await turn(record)


class CoreService:
    def __init__(self, workspace_root: str | Path) -> None:
        self.sessions = SessionStore()
        self.workspace_root = Path(workspace_root)

    async def events(self, user_id: str, session_id: str, prompt: str) -> AsyncIterator[dict]:
        if not user_id or not session_id or not prompt:
            raise ValueError("user_id, session_id and prompt are required")

        async def turn(record: SessionRecord):
            workspace = manager_workspace_path(
                self.workspace_root,
                f"{user_id}/{session_id}",
            )
            record.context.append(prompt)
            yield {"type": "session_started", "session_id": session_id}
            yield {"type": "workspace_selected", "path": str(workspace)}
            if prompt == "__fail__":
                yield {"type": "agent_stream_failed", "message": "agent stream failed"}
                return
            await asyncio.sleep(0)
            yield {"type": "message", "content": f"received: {prompt}"}
            yield {"type": "reply_end", "context_size": len(record.context)}

        lock = self.sessions._locks[(user_id, session_id)]
        async with lock:
            record = self.sessions.records.setdefault(
                (user_id, session_id),
                SessionRecord(user_id, session_id),
            )
            async for event in turn(record):
                yield event


def format_sse(event: dict) -> str:
    return f"event: {event['type']}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"


def create_app(workspace_root: str | Path) -> FastAPI:
    service = CoreService(workspace_root)
    app = FastAPI(title="AgentScope Core Service Lesson")
    app.state.service = service

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/sessions/{user_id}/{session_id}/stream")
    async def stream(user_id: str, session_id: str, prompt: str):
        if not prompt:
            raise HTTPException(status_code=400, detail="prompt is required")

        async def body():
            try:
                async for event in service.events(user_id, session_id, prompt):
                    yield format_sse(event)
            except Exception:
                yield format_sse({"type": "agent_stream_failed", "message": "agent stream failed"})

        return StreamingResponse(body(), media_type="text/event-stream")

    return app
