"""初级模块 1 的命令行入口。"""

import argparse
import asyncio

from lesson_app.config import DeepSeekSettings
from lesson_app.logging_setup import configure_logging
from lesson_app.service import LessonService


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--scenario",
        choices=("react", "structured", "interrupt", "all"),
        default="react",
    )
    parser.add_argument("--city", default="Hangzhou")
    args = parser.parse_args()

    settings = DeepSeekSettings.from_env()
    configure_logging(settings.log_level)
    service = LessonService(settings)

    if args.scenario in ("react", "all"):
        print((await service.react_with_confirmation(args.city)).model_dump_json(indent=2))
    if args.scenario in ("structured", "all"):
        print((await service.structured_output(args.city)).model_dump_json(indent=2))
    if args.scenario in ("interrupt", "all"):
        print((await service.interrupt_parked_reply(args.city)).model_dump_json(indent=2))


if __name__ == "__main__":
    asyncio.run(main())
