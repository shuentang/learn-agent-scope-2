"""第 4 课命令行入口。"""
import argparse
import asyncio
import json
import sys

from lesson_app.config import Settings
from lesson_app.knowledge import load_sae_chunks
from lesson_app.service import ask_agent, index_excel, search_excel


async def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", required=True, choices=("preflight", "index", "search", "ask"))
    parser.add_argument("--question")
    parser.add_argument("--code", action="append", help="仅索引指定 SAE code；可重复传入。")
    args = parser.parse_args()
    settings = Settings.from_env()
    if args.mode == "preflight":
        chunks = load_sae_chunks(settings.excel_path)
        print(json.dumps({"excel_rows": len(chunks), "collection": settings.collection, "model_path": str(settings.model_path)}, ensure_ascii=False))
    elif args.mode == "index":
        print(json.dumps({"indexed_rows": await index_excel(settings, set(args.code) if args.code else None)}, ensure_ascii=False))
    else:
        if not args.question:
            parser.error("--question 为 search 和 ask 的必填参数")
        if args.mode == "search":
            print(json.dumps(await search_excel(settings, args.question), ensure_ascii=False, indent=2))
        else:
            result = await ask_agent(settings, args.question)
            print(json.dumps({"hint_injected": result.hint_injected, "answer": result.answer}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
