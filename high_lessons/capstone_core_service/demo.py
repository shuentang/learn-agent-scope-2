import asyncio
import tempfile

from lesson import CoreService, format_sse


async def main() -> None:
    with tempfile.TemporaryDirectory() as temp:
        async for event in CoreService(temp).events("demo-user", "demo-session", "hello AgentScope"):
            print(format_sse(event), end="")


if __name__ == "__main__":
    asyncio.run(main())
