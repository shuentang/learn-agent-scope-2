"""高级第 1 课的四种 SSE 场景命令行演示。"""
import argparse
import asyncio
import json
from collections.abc import AsyncIterator

from agentscope.event import ReplyEndEvent, ReplyStartEvent, TextBlockDeltaEvent
from agentscope.types import ReplyFinishedReason

from lesson import stream_agent_events


class DemoRequest:
    """模拟客户端连接状态。"""

    def __init__(self, disconnected: bool = False) -> None:
        self.disconnected = disconnected

    async def is_disconnected(self) -> bool:
        return self.disconnected


class DemoAgent:
    """产生固定 AgentScope 事件的临时 Agent。"""

    def __init__(self, name: str, *, fail: bool = False, delay: float = 0) -> None:
        self.name = name
        self.fail = fail
        self.delay = delay
        self.closed = False

    async def _events(self, _input: object) -> AsyncIterator[object]:
        try:
            yield ReplyStartEvent(
                session_id="temporary",
                reply_id=f"reply-{self.name}",
                name=self.name,
            )
            if self.delay:
                await asyncio.sleep(self.delay)
            if self.fail:
                raise RuntimeError("demo upstream failure")
            yield TextBlockDeltaEvent(
                reply_id=f"reply-{self.name}",
                block_id="text-1",
                delta="P0302",
            )
            yield ReplyEndEvent(
                session_id="temporary",
                reply_id=f"reply-{self.name}",
                finished_reason=ReplyFinishedReason.COMPLETED,
            )
        finally:
            self.closed = True

    def reply_stream(self, inputs: object) -> AsyncIterator[object]:
        return self._events(inputs)


async def consume(agent: DemoAgent, *, disconnected: bool = False) -> dict[str, object]:
    """消费 SSE，并将输出转为便于阅读的摘要。"""
    chunks = [
        chunk
        async for chunk in stream_agent_events(
            DemoRequest(disconnected=disconnected),
            agent,
            "P0302 是什么？",
        )
    ]
    return {
        "agent": agent.name,
        "events": [
            line.removeprefix("event: ")
            for chunk in chunks
            for line in chunk.splitlines()
            if line.startswith("event: ")
        ],
        "upstream_closed": agent.closed,
    }


async def run(mode: str) -> object:
    """执行一种验收场景。"""
    if mode == "normal":
        return await consume(DemoAgent("normal"))
    if mode == "error":
        return await consume(DemoAgent("error", fail=True))
    if mode == "disconnect":
        return await consume(DemoAgent("disconnect"), disconnected=True)
    first, second = await asyncio.gather(
        consume(DemoAgent("first", delay=0.01)),
        consume(DemoAgent("second", delay=0.01)),
    )
    return {"mode": "concurrent", "streams": [first, second]}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode",
        choices=("normal", "error", "disconnect", "concurrent"),
        default="normal",
    )
    print(json.dumps(asyncio.run(run(parser.parse_args().mode)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
