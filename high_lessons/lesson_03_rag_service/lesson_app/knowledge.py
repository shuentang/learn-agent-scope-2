"""Excel 标准化与 AgentScope KnowledgeBase 装配。"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from pathlib import Path

from agentscope.credential import DashScopeCredential
from agentscope.embedding import DashScopeEmbeddingModel
from agentscope.message import TextBlock
from agentscope.rag import Chunk, KnowledgeBase, MilvusLiteStore

from .config import Settings


REQUIRED_COLUMNS = {"code", "title", "description", "brand", "source_file", "category"}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_sae_chunks(excel_path: Path) -> list[Chunk]:
    from openpyxl import load_workbook

    workbook = load_workbook(excel_path, read_only=True, data_only=True)
    try:
        if "codes" not in workbook.sheetnames:
            raise ValueError("Excel 缺少 codes sheet。")
        rows: Iterable[tuple[object, ...]] = workbook["codes"].iter_rows(values_only=True)
        headers = [str(value or "").strip() for value in next(rows)]
        missing = REQUIRED_COLUMNS - set(headers)
        if missing:
            raise ValueError(f"Excel 缺少必填列：{', '.join(sorted(missing))}")
        index = {name: headers.index(name) for name in headers}
        chunks: list[Chunk] = []
        codes: set[str] = set()
        for row_number, row in enumerate(rows, start=2):
            code = str(row[index["code"]] or "").strip().upper()
            if not code:
                raise ValueError(f"第 {row_number} 行 code 为空。")
            if code in codes:
                raise ValueError(f"code 重复：{code}")
            codes.add(code)
            title = str(row[index["title"]] or "").strip()
            description = str(row[index["description"]] or "").strip()
            chunks.append(
                Chunk(
                    content=TextBlock(text=f"故障码：{code}\n标题：{title}\n描述：{description}"),
                    source=excel_path.name,
                    chunk_index=len(chunks),
                    total_chunks=0,
                    metadata={
                        "code": code,
                        "brand": str(row[index["brand"]] or "").strip(),
                        "source_file": str(row[index["source_file"]] or "").strip(),
                        "category": str(row[index["category"]] or "").strip(),
                        "source_row": row_number,
                    },
                ),
            )
        for chunk in chunks:
            chunk.total_chunks = len(chunks)
        return chunks
    finally:
        workbook.close()


def build_knowledge_base(
    settings: Settings,
    metadata_filter: dict[str, str] | None = None,
) -> tuple[MilvusLiteStore, KnowledgeBase]:
    embedding = DashScopeEmbeddingModel(
        credential=DashScopeCredential(api_key=settings.dashscope_api_key),
        model=settings.dashscope_embedding_model,
        dimensions=settings.dashscope_embedding_dimensions,
    )
    store = MilvusLiteStore(
        uri=settings.milvus_uri,
        client_kwargs={"token": settings.milvus_token},
        batch_size=settings.batch_size,
    )
    return store, KnowledgeBase(
        name="SAE DTC RAG lesson 3",
        description="SAE 故障码、标题、描述和来源行。",
        embedding_model=embedding,
        vector_store=store,
        collection=settings.collection,
        metadata_filter=metadata_filter,
    )
