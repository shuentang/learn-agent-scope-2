"""用于全量索引恢复的本地 SQLite 检查点。"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class IndexIdentity:
    source_sha256: str
    embedding_model: str
    embedding_dimensions: int
    collection: str
    total_chunks: int


class CheckpointStore:
    """只确认已成功写入 Milvus 的批次。"""

    def __init__(self, path: Path) -> None:
        self.path = path

    def open(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS manifest (
                id INTEGER PRIMARY KEY CHECK (id = 1), source_sha256 TEXT NOT NULL,
                embedding_model TEXT NOT NULL, embedding_dimensions INTEGER NOT NULL,
                collection_name TEXT NOT NULL, total_chunks INTEGER NOT NULL)""",
            )
            conn.commit()
            conn.execute(
                """CREATE TABLE IF NOT EXISTS completed_batch (
                batch_number INTEGER PRIMARY KEY)""",
            )
            conn.commit()

    def verify_or_create(self, identity: IndexIdentity) -> None:
        self.open()
        with closing(sqlite3.connect(self.path)) as conn:
            row = conn.execute("SELECT * FROM manifest WHERE id = 1").fetchone()
            values = (
                identity.source_sha256,
                identity.embedding_model,
                identity.embedding_dimensions,
                identity.collection,
                identity.total_chunks,
            )
            if row is None:
                conn.execute(
                    "INSERT INTO manifest VALUES (1, ?, ?, ?, ?, ?)", values,
                )
            elif tuple(row[1:]) != values:
                raise RuntimeError(
                    "检查点与当前 Excel、Embedding 或 collection 不一致；"
                    "请使用新的检查点路径，或确认后删除本课程 runtime 检查点。",
                )
            conn.commit()

    def completed_batches(self) -> set[int]:
        self.open()
        with closing(sqlite3.connect(self.path)) as conn:
            return {row[0] for row in conn.execute("SELECT batch_number FROM completed_batch")}

    def mark_completed(self, batch_number: int) -> None:
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute(
                "INSERT OR IGNORE INTO completed_batch(batch_number) VALUES (?)",
                (batch_number,),
            )
            conn.commit()
