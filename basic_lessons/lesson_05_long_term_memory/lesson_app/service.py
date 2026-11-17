"""Mem0 长期记忆的真实构建与 AgentScope 注入。"""
import os
from dataclasses import dataclass

from agentscope.agent import Agent, InjectionConfig, ReActConfig
from agentscope.credential import DashScopeCredential, DeepSeekCredential
from agentscope.embedding import DashScopeEmbeddingModel
from agentscope.message import Msg, UserMsg
from agentscope.middleware import Mem0Middleware
from agentscope.model import DeepSeekChatModel

from .config import Settings


AGENT_ID = "lesson5-memory-agent"


@dataclass(frozen=True)
class MemoryAnswer:
    answer: str
    memory_injected: bool


def validate_user_id(user_id: str) -> str:
    normalized = user_id.strip()
    if not normalized:
        raise ValueError("user_id 不能为空。")
    return normalized


def build_middleware(settings: Settings, user_id: str) -> Mem0Middleware:
    """构建使用课程目录本地存储的 Mem0Middleware。"""
    user_id = validate_user_id(user_id)
    settings.memory_dir.mkdir(parents=True, exist_ok=True)
    # mem0 在 import 时读取 MEM0_DIR；先固定该目录，避免使用 ~/.mem0。
    os.environ["MEM0_DIR"] = str(settings.memory_dir)

    from mem0.configs.base import MemoryConfig

    memory_config = MemoryConfig(
        vector_store={
            "provider": "qdrant",
            "config": {
                "collection_name": settings.collection,
                "embedding_model_dims": settings.dashscope_embedding_dimensions,
                "path": str(settings.memory_dir / "qdrant"),
            },
        },
        history_db_path=str(settings.memory_dir / "history.db"),
    )
    chat_model = DeepSeekChatModel(
        credential=DeepSeekCredential(
            api_key=settings.llm_api_key,
            base_url=settings.llm_url,
        ),
        model=settings.llm_model,
        stream=True,
        client_kwargs={"timeout": settings.llm_timeout_seconds},
    )
    embedding_model = DashScopeEmbeddingModel(
        credential=DashScopeCredential(api_key=settings.dashscope_api_key),
        model=settings.dashscope_embedding_model,
        dimensions=settings.dashscope_embedding_dimensions,
    )
    return Mem0Middleware(
        user_id=user_id,
        agent_id=AGENT_ID,
        chat_model=chat_model,
        embedding_model=embedding_model,
        mem0_config=memory_config,
        mode="static_control",
        top_k=3,
        await_write=True,
    )


async def ask_with_memory(
    settings: Settings,
    user_id: str,
    question: str,
) -> MemoryAnswer:
    """执行一次真实检索、注入、回复和写回。"""
    if not question.strip():
        raise ValueError("question 不能为空。")
    middleware = build_middleware(settings, user_id)
    model = DeepSeekChatModel(
        credential=DeepSeekCredential(
            api_key=settings.llm_api_key,
            base_url=settings.llm_url,
        ),
        model=settings.llm_model,
        stream=True,
        client_kwargs={"timeout": settings.llm_timeout_seconds},
    )
    agent = Agent(
        name=AGENT_ID,
        system_prompt=(
            "你是车辆诊断助理。只在当前问题与长期记忆直接相关时引用记忆；"
            "不要把用户 A 的信息归因给其他用户。"
        ),
        model=model,
        middlewares=[middleware],
        react_config=ReActConfig(max_iters=settings.max_loop),
        injection_config=InjectionConfig(inject_runtime_state=False),
    )
    final_msg: Msg | None = None
    async for event in agent.reply_stream(
        UserMsg(name="user", content=question),
        yield_final_msg=True,
    ):
        if isinstance(event, Msg):
            final_msg = event
    if final_msg is None:
        raise RuntimeError("Agent 未返回最终 Msg。")
    memory_injected = any(
        getattr(message, "name", None) == "memory"
        for message in agent.state.context
    )
    return MemoryAnswer(
        answer=final_msg.get_text_content(),
        memory_injected=memory_injected,
    )
