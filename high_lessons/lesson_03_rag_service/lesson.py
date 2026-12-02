"""高级第 3 课命令行入口。"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from lesson_app.config import Settings
from lesson_app.evaluation import evaluate
from lesson_app.service import ask_agent, index_excel, preflight, search_excel, to_json


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode", required=True,
        choices=("preflight", "index", "resume", "search", "ask", "evaluate"),
    )
    parser.add_argument("--question")
    parser.add_argument("--code", action="append", help="只索引指定真实 DTC；不写全量检查点。")
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()
    settings = Settings.from_env()
    if args.mode == "preflight":
        payload = await preflight(settings)
    elif args.mode in {"index", "resume"}:
        payload = to_json(await index_excel(settings, set(args.code) if args.code else None))
    elif args.mode == "evaluate":
        payload = await evaluate(settings, args.top_k)
    else:
        if not args.question:
            parser.error("--question 为 search 和 ask 的必填参数")
        result = await (
            search_excel(settings, args.question, args.top_k)
            if args.mode == "search" else ask_agent(settings, args.question)
        )
        payload = to_json(result)
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=to_json))


if __name__ == "__main__":
    asyncio.run(main())
