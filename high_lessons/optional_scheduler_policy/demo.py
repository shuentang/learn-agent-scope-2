import asyncio

from lesson import LocalScheduler


async def main() -> None:
    scheduler = LocalScheduler()
    handle = scheduler.create(lambda: asyncio.sleep(0, result="scheduled task completed"))
    print(await scheduler.wait(handle))
    await scheduler.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
