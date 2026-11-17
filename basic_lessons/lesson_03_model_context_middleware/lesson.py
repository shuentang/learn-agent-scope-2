"""初级模块 3、4 的命令行入口。"""

import argparse
import asyncio
from pathlib import Path

from lesson_app.models import DeterministicEmbeddingModel, StreamingTTSModel
from lesson_app.service import run_context_compression_scenario, run_live_scenario, run_middleware_scenario


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("offline", "live"), default="offline")
    args = parser.parse_args()
    if args.mode == "live":
        output_dir = Path(__file__).resolve().parent / "runtime_output"
        print(await run_live_scenario(output_dir))
        return
    embedding = DeterministicEmbeddingModel(batch_size=1)
    vectors = await embedding(["刹车", "滤芯"])
    tts = StreamingTTSModel(credential=None, model="lesson-tts")
    audio = [chunk async for chunk in await tts.synthesize("课程语音")]
    text, trace = await run_middleware_scenario()
    summary, before, after = await run_context_compression_scenario()
    print({"embedding_vectors": vectors.embeddings, "tts_chunks": len(audio)})
    print({"reply": text, "hook_trace": trace})
    print({"context_before": before, "context_after": after, "summary": summary})


if __name__ == "__main__":
    asyncio.run(main())
