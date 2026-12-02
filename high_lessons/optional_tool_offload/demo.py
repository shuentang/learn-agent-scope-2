import asyncio

from lesson import LocalOffloadRunner, ToolDescriptor


async def main() -> None:
    runner = LocalOffloadRunner()

    async def slow() -> str:
        await asyncio.sleep(0.05)
        return "tool completed"

    result = await runner.run(ToolDescriptor("slow"), slow, timeout=0.001)
    print("first response:", result)
    if hasattr(result, "task_id"):
        print("completion:", await runner.wait(result.task_id))


if __name__ == "__main__":
    asyncio.run(main())
