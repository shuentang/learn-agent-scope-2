"""合并课程的可执行场景。"""

import base64
import json
from pathlib import Path

from agentscope.agent import Agent, ContextConfig, InjectionConfig, ReActConfig
from agentscope.message import AssistantMsg, TextBlock, ToolCallBlock, UserMsg
from agentscope.model import ChatResponse
from agentscope.permission import PermissionBehavior, PermissionDecision
from agentscope.tool import FunctionTool, Toolkit

from .middleware import TraceMiddleware
from .config import LiveModelSettings
from .models import ScriptedChatModel, build_live_models


async def run_middleware_scenario() -> tuple[str, list[str]]:
    """运行一次 Tool 调用，返回最终文本和 Hook 顺序。"""
    trace: list[str] = []

    async def lookup_part(sku: str) -> str:
        """查询课程用 SKU。"""
        return f"{sku}: 已找到课程模拟配件"

    tool = FunctionTool(
        lookup_part,
        permission=PermissionDecision(
            behavior=PermissionBehavior.ALLOW,
            message="课程实验自动允许只读查询。",
        ),
    )
    model = ScriptedChatModel([
        [ChatResponse(content=[ToolCallBlock(id="lookup-1", name="lookup_part", input=json.dumps({"sku": "P-100"}))], is_last=True)],
        [ChatResponse(content=[TextBlock(text="配件查询完成")], is_last=True)],
    ])
    agent = Agent(name="model-context-lesson", system_prompt="执行课程实验。", model=model, toolkit=Toolkit(tools=[tool]), middlewares=[TraceMiddleware(trace)], react_config=ReActConfig(max_iters=3), injection_config=InjectionConfig(inject_runtime_state=False))
    result = await agent.reply(UserMsg(name="user", content="查询 P-100"))
    return result.get_text_content(), trace


async def run_context_compression_scenario() -> tuple[str, int, int]:
    """压缩旧上下文，验证 summary 替换与最近消息保留。"""
    model = ScriptedChatModel(
        [ChatResponse(content=[TextBlock(text="完成")], is_last=True)],
        context_size=1_000,
    )
    agent = Agent(name="context-lesson", system_prompt="课程实验。", model=model, context_config=ContextConfig(trigger_ratio=0.1, reserve_ratio=0.05), injection_config=InjectionConfig(inject_runtime_state=False))
    agent.state.context = [UserMsg(name="user", content="旧上下文 " * 30), AssistantMsg(name="assistant", content="旧回复 " * 30), UserMsg(name="user", content="最近消息")]
    before = len(agent.state.context)
    await agent.compress_context()
    return str(agent.state.summary), before, len(agent.state.context)


async def run_live_scenario(output_dir: Path) -> dict[str, object]:
    """调用真实 Chat、Embedding、TTS，并写出本次音频结果。"""
    settings = LiveModelSettings.from_env()
    chat, embedding, tts = build_live_models(settings)
    trace: list[str] = []
    agent = Agent(
        name="live-model-context-lesson",
        system_prompt="你是汽车售后技术助手。用两句中文说明 P0302 的含义和首要排查项。",
        model=chat,
        middlewares=[TraceMiddleware(trace)],
        context_config=ContextConfig(trigger_ratio=0.8, reserve_ratio=0.1),
    )
    answer = await agent.reply(UserMsg(name="user", content="解释 P0302。"))
    embedding_response = await embedding(["P0302", answer.get_text_content()])
    tts_response = await tts.synthesize(answer.get_text_content())
    chunks = [item async for item in tts_response] if hasattr(tts_response, "__aiter__") else [tts_response]
    audio = b"".join(base64.b64decode(item.content.source.data) for item in chunks if item.content is not None)
    output_dir.mkdir(parents=True, exist_ok=True)
    audio_path = output_dir / "live_tts.wav"
    audio_path.write_bytes(audio)
    return {
        "answer": answer.get_text_content(),
        "embedding_dimensions": len(embedding_response.embeddings[0]),
        "embedding_count": len(embedding_response.embeddings),
        "tts_chunks": len(chunks),
        "audio_path": str(audio_path),
        "hook_trace": trace,
    }
