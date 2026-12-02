"""真实索引、检索和 Agent 回答服务。"""
from dataclasses import dataclass
import re

from agentscope.agent import Agent, InjectionConfig, ReActConfig
from agentscope.credential import DeepSeekCredential
from agentscope.event import HintBlockEvent
from agentscope.message import Msg, UserMsg
from agentscope.middleware import RAGMiddleware
from agentscope.model import DeepSeekChatModel

from .config import Settings
from .knowledge import build_knowledge_base, load_sae_chunks


_DTC_CODE_PATTERN = re.compile(r"\b([BCPU]\d{4})\b", re.IGNORECASE)


def extract_dtc_code(question: str) -> str | None:
    """返回问题中第一个标准 DTC code，用于 Milvus metadata 精确过滤。"""
    match = _DTC_CODE_PATTERN.search(question)
    return match.group(1).upper() if match else None


@dataclass(frozen=True)
class AnswerResult:
    answer: str
    hint_injected: bool


async def index_excel(settings: Settings, codes: set[str] | None = None) -> int:
    store, knowledge_base = build_knowledge_base(settings)
    chunks = load_sae_chunks(settings.excel_path)
    if codes is not None:
        chunks = [chunk for chunk in chunks if chunk.metadata["code"] in codes]
        if not chunks:
            raise ValueError("Excel 中未找到指定 code。")
    async with store:
        # EmbeddingModelBase 会并发处理一次调用中的所有 batch。外层分批可
        # 防止 9,533 条 Excel 记录同时触发数百个 DashScope 请求。
        for start in range(0, len(chunks), 100):
            await knowledge_base.insert_document(
                chunks[start : start + 100],
                document_id=settings.excel_path.name,
            )
    return len(chunks)


async def search_excel(settings: Settings, question: str, top_k: int = 3) -> list[dict]:
    code = extract_dtc_code(question)
    store, knowledge_base = build_knowledge_base(
        settings,
        metadata_filter={"code": code} if code else None,
    )
    async with store:
        results = await knowledge_base.search([question], top_k=top_k)
    return [
        {
            "score": result.score,
            "code": result.chunk.metadata["code"],
            "title": result.chunk.content.text.split("\n")[1].removeprefix("标题："),
            "source_row": result.chunk.metadata["source_row"],
        }
        for result in results
    ]


async def ask_agent(settings: Settings, question: str) -> AnswerResult:
    code = extract_dtc_code(question)
    store, knowledge_base = build_knowledge_base(
        settings,
        metadata_filter={"code": code} if code else None,
    )
    model = DeepSeekChatModel(
        credential=DeepSeekCredential(api_key=settings.llm_api_key, base_url=settings.llm_url),
        model=settings.llm_model,
        stream=True,
        client_kwargs={"timeout": settings.llm_timeout_seconds},
    )
    middleware = RAGMiddleware(
        knowledge_bases=[knowledge_base],
        parameters=RAGMiddleware.Parameters(
            mode="static",
            top_k=3,
            # 显式 DTC 已由 metadata.code 精确约束，不能再因自然语言
            # 余弦分数偏低而丢弃唯一正确记录。
            score_threshold=None if code else 0.65,
            emit_hint_event=True,
        ),
    )
    agent = Agent(
        name="sae-rag-agent",
        system_prompt=(
            "你是 SAE 故障码助手。只能依据检索片段回答；必须列出引用的故障码。"
            "无检索结果时明确说明未找到。若用户问题包含 DTC code，检索片段必须只包含同一 code。"
        ),
        model=model,
        middlewares=[middleware],
        react_config=ReActConfig(max_iters=settings.max_loop),
        injection_config=InjectionConfig(inject_runtime_state=False),
    )
    hint_injected = False
    final_msg: Msg | None = None
    async with store:
        async for event in agent.reply_stream(UserMsg(name="user", content=question), yield_final_msg=True):
            hint_injected = hint_injected or isinstance(event, HintBlockEvent)
            if isinstance(event, Msg):
                final_msg = event
    if final_msg is None:
        raise RuntimeError("Agent 未返回最终 Msg")
    return AnswerResult(answer=final_msg.get_text_content(), hint_injected=hint_injected)
