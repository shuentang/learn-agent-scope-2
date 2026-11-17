"""模块 2：Toolkit 离线场景与真实 DeepSeek Agent 入口。"""

import argparse
import asyncio

from agentscope.state import AgentState

from lesson_app.config import DeepSeekSettings
from lesson_app.service import close_demo_toolkit, open_demo_toolkit, run_deepseek_toolkit_demo, run_scenario


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("offline", "deepseek"), default="deepseek")
    parser.add_argument("--question", default="我的车报码 P0302，请查询含义并给出检查建议。")
    args = parser.parse_args()

    if args.mode == "offline":
        toolkit, mcp_client = await open_demo_toolkit()
        try:
            for scenario, value in (("diagnosis", "P0302"), ("parts", "点火线圈"), ("aftersales", "A10086")):
                skill, result = await run_scenario(toolkit, scenario, value, AgentState())
                print(f"[{scenario}] Skill: {skill.splitlines()[0]}")
                print(f"[{scenario}] Tool: {result}")
        finally:
            await close_demo_toolkit(mcp_client)
        return

    result = await run_deepseek_toolkit_demo(args.question, DeepSeekSettings.from_env())
    print(f"Tool 调用顺序: {' -> '.join(result.tool_names) or '无'}")
    print(f"事件类型: {', '.join(dict.fromkeys(result.event_types))}")
    print(f"回答: {result.answer}")


if __name__ == "__main__":
    asyncio.run(main())
