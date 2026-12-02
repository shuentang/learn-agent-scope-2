"""全量索引、检索、回答和评估服务。"""

from __future__ import annotations

import asyncio
import re
from dataclasses import asdict, dataclass

from agentscope.agent import Agent, InjectionConfig, ReActConfig
from agentscope.credential import DeepSeekCredential
from agentscope.event import HintBlockEvent
from agentscope.message import Msg, UserMsg
from agentscope.middleware import RAGMiddleware
from agentscope.model import DeepSeekChatModel
from agentscope.rag import Chunk

from .checkpoint import CheckpointStore, IndexIdentity
from .config import Settings
from .knowledge import build_knowledge_base, file_sha256, load_sae_chunks


_DTC_CODE = re.compile(r"\b([BCPU][0-9A-F]{4})\b", re.IGNORECASE)


@dataclass(frozen=True)
class Citation:
    code: str
    source_file: str
    source_row: int
    score: float


@dataclass(frozen=True)
class SearchResult:
    citations: list[Citation]
    status: str


@dataclass(frozen=True)
class AnswerResult:
    answer: str | None
    citations: list[Citation]
    status: str
    hint_injected: bool


@dataclass(frozen=True)
class IndexProgress:
    total_chunks: int
    completed_batches: int
    skipped_batches: int
    document_id: str


def extract_dtc_code(question: str) -> str | None:
    match = _DTC_CODE.search(question)
    return match.group(1).upper() if match else None


def batches(chunks: list[Chunk], batch_size: int):
    if batch_size <= 0:
        raise ValueError("batch_size 必须大于 0。")
    for number, start in enumerate(range(0, len(chunks), batch_size)):
        yield number, chunks[start : start + batch_size]


def is_retryable(error: BaseException) -> bool:
    if isinstance(error, (TimeoutError, asyncio.TimeoutError, ConnectionError)):
        return True
    text = str(error).lower()
    if any(token in text for token in ("401", "403", "auth", "api key", "dimension", "schema")):
        return False
    return any(token in text for token in ("429", "rate limit", "timeout", "temporar", "connection", "503", "502"))


async def _insert_with_retry(knowledge_base, batch: list[Chunk], document_id: str, settings: Settings) -> None:
    for attempt in range(1, settings.retry_attempts + 1):
        try:
            await asyncio.wait_for(
                knowledge_base.insert_document(batch, document_id=document_id),
                timeout=settings.llm_timeout_seconds,
            )
            return
        except Exception as error:
            if attempt == settings.retry_attempts or not is_retryable(error):
                raise
            await asyncio.sleep(settings.retry_backoff_seconds * attempt)


async def preflight(settings: Settings) -> dict:
    if not settings.excel_path.is_file():
        raise FileNotFoundError(f"未找到 Excel：{settings.excel_path}")
    chunks = load_sae_chunks(settings.excel_path)
    store, _ = build_knowledge_base(settings)
    async with store:
        exists = await store.has_collection(settings.collection)
    return {
        "excel_rows": len(chunks),
        "excel_sha256": file_sha256(settings.excel_path),
        "collection": settings.collection,
        "collection_exists": exists,
        "batch_size": settings.batch_size,
    }


async def index_excel(settings: Settings, codes: set[str] | None = None) -> IndexProgress:
    chunks = load_sae_chunks(settings.excel_path)
    if codes is not None:
        wanted = {code.upper() for code in codes}
        chunks = [chunk for chunk in chunks if chunk.metadata["code"] in wanted]
        if not chunks:
            raise ValueError("Excel 中未找到指定 code。")
    source_hash = file_sha256(settings.excel_path)
    document_id = f"sae:{source_hash}"
    checkpoint = None if codes is not None else CheckpointStore(settings.checkpoint_path)
    completed: set[int] = set()
    if checkpoint:
        checkpoint.verify_or_create(
            IndexIdentity(
                source_sha256=source_hash,
                embedding_model=settings.dashscope_embedding_model,
                embedding_dimensions=settings.dashscope_embedding_dimensions,
                collection=settings.collection,
                total_chunks=len(chunks),
            ),
        )
        completed = checkpoint.completed_batches()

    store, knowledge_base = build_knowledge_base(settings)
    indexed = skipped = 0
    async with store:
        for number, batch in batches(chunks, settings.batch_size):
            if number in completed:
                skipped += 1
                continue
            await _insert_with_retry(knowledge_base, batch, document_id, settings)
            if checkpoint:
                checkpoint.mark_completed(number)
            indexed += 1
            if settings.request_interval_seconds:
                await asyncio.sleep(settings.request_interval_seconds)
    return IndexProgress(len(chunks), indexed, skipped, document_id)


def _citations(results) -> list[Citation]:
    return [
        Citation(
            code=result.chunk.metadata["code"],
            source_file=result.chunk.metadata["source_file"],
            source_row=result.chunk.metadata["source_row"],
            score=result.score,
        )
        for result in results
    ]


async def search_excel(settings: Settings, question: str, top_k: int = 3) -> SearchResult:
    if not question.strip():
        raise ValueError("question 不能为空。")
    code = extract_dtc_code(question)
    store, knowledge_base = build_knowledge_base(
        settings, {"code": code} if code else None,
    )
    async with store:
        results = await knowledge_base.search(
            [question], top_k=top_k, score_threshold=None if code else 0.65,
        )
    citations = _citations(results)
    return SearchResult(citations, "matched" if citations else "no_match")


async def ask_agent(settings: Settings, question: str) -> AnswerResult:
    result = await search_excel(settings, question)
    if not result.citations:
        return AnswerResult(None, [], "no_match", False)
    code = extract_dtc_code(question)
    store, knowledge_base = build_knowledge_base(
        settings, {"code": code} if code else None,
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
            mode="static", top_k=3,
            score_threshold=None if code else 0.65,
            emit_hint_event=True,
        ),
    )
    agent = Agent(
        name="sae-rag-service-agent",
        system_prompt=(
            "你是 SAE 故障码助手。只能依据检索片段回答。"
            "回答结尾列出引用的 SAE code；无片段时明确说明未找到。"
        ),
        model=model,
        middlewares=[middleware],
        react_config=ReActConfig(max_iters=settings.max_loop),
        injection_config=InjectionConfig(inject_runtime_state=False),
    )
    hint_injected = False
    final: Msg | None = None
    async with store:
        async for event in agent.reply_stream(UserMsg(name="user", content=question), yield_final_msg=True):
            hint_injected = hint_injected or isinstance(event, HintBlockEvent)
            if isinstance(event, Msg):
                final = event
    if final is None:
        raise RuntimeError("Agent 未返回最终 Msg。")
    return AnswerResult(final.get_text_content(), result.citations, "matched", hint_injected)


def to_json(value):
    if hasattr(value, "__dataclass_fields__"):
        return asdict(value)
    raise TypeError(f"无法序列化 {type(value)!r}")
