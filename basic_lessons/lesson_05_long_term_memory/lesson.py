"""第 5 课命令行入口。"""
import argparse
import asyncio
import json
import sys

from lesson_app.config import Settings
from lesson_app.service import ask_with_memory, validate_user_id


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="第 5 课：Mem0 长期记忆")
    parser.add_argument("--mode", choices=("preflight", "ask"), required=True)
    parser.add_argument("--user-id", default="student-a")
    parser.add_argument("--question")
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    settings = Settings.from_env()
    user_id = validate_user_id(args.user_id)
    if args.mode == "preflight":
        print(json.dumps({
            "memory_dir": str(settings.memory_dir),
            "collection": settings.collection,
            "embedding_dimensions": settings.dashscope_embedding_dimensions,
            "user_id": user_id,
        }, ensure_ascii=False))
        return
    if not args.question:
        raise ValueError("--mode ask 需要 --question。")
    result = await ask_with_memory(settings, user_id, args.question)
    print(json.dumps({
        "memory_injected": result.memory_injected,
        "answer": result.answer,
    }, ensure_ascii=False))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    asyncio.run(main())
