"""第 6 课：LocalWorkspace 与 Offloader 的最小可运行实验。"""
import argparse
import asyncio
import base64
import json
from pathlib import Path

from agentscope.message import Base64Source, DataBlock, TextBlock, ToolResultBlock, UserMsg
from agentscope.message import ToolResultState
from agentscope.workspace import LocalWorkspace


WORKDIR = Path(__file__).resolve().parent / "runtime-workspace"


def make_data_block() -> DataBlock:
    """构造一个无需外部服务的内联文本文件。"""
    return DataBlock(
        source=Base64Source(
            data=base64.b64encode("P0302: 检查点火线圈".encode()).decode(),
            media_type="text/plain",
        ),
        name="diagnosis.txt",
    )


async def run(session_id: str) -> dict[str, str]:
    """卸载一条 Context、一个 ToolResult 和一个 DataBlock。"""
    workspace = LocalWorkspace(workdir=str(WORKDIR))
    await workspace.initialize()
    try:
        data_block = make_data_block()
        context_path = await workspace.offload_context(
            session_id,
            [
                UserMsg(
                    name="user",
                    content=[TextBlock(text="请分析附件"), data_block],
                ),
            ],
        )
        tool_result_path = await workspace.offload_tool_result(
            session_id,
            ToolResultBlock(
                id="diagnosis-result",
                name="read_dtc",
                output=[TextBlock(text="检测到 P0302。"), data_block],
                state=ToolResultState.SUCCESS,
            ),
        )
        offloaded_data = await workspace.offload_data_block(data_block)
        return {
            "workspace": str(WORKDIR),
            "context_path": context_path,
            "tool_result_path": tool_result_path,
            "data_url": str(offloaded_data.source.url),
        }
    finally:
        await workspace.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--session-id", default="student-a")
    args = parser.parse_args()
    print(json.dumps(asyncio.run(run(args.session_id)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
