"""第 3 课配置。只读取环境变量，不输出密钥。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
COURSE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXCEL = Path(
    r"C:\Users\Administrator\Desktop\S02OBD诊断报告\汽修数据\D01SAE数据"
    r"\SAE的衍生品\OBDex-main\data\generic\sae_yaml_export.xlsx",
)


def load_env_file(path: Path = PROJECT_ROOT / ".env") -> None:
    """加载根目录 `.env`，已有环境变量优先。"""
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"缺少配置：{name}")
    return value


@dataclass(frozen=True)
class Settings:
    excel_path: Path
    milvus_uri: str
    milvus_token: str
    collection: str
    llm_url: str
    llm_api_key: str
    llm_model: str
    llm_timeout_seconds: float
    max_loop: int
    dashscope_api_key: str
    dashscope_embedding_model: str
    dashscope_embedding_dimensions: int
    batch_size: int
    request_interval_seconds: float
    retry_attempts: int
    retry_backoff_seconds: float
    checkpoint_path: Path

    @classmethod
    def from_env(cls) -> "Settings":
        load_env_file()
        return cls(
            excel_path=Path(os.environ.get("SAE_EXCEL_PATH", DEFAULT_EXCEL)),
            milvus_uri=required("MILVUS_URI"),
            milvus_token=required("MILVUS_TOKEN"),
            collection=os.environ.get("LESSON3_COLLECTION", "dtc_sae_lesson3_v1"),
            llm_url=required("LLM_URL"),
            llm_api_key=required("LLM_API_KEY"),
            llm_model=required("LLM_MODEL"),
            llm_timeout_seconds=float(required("LLM_TIMEOUT_SECONDS")),
            max_loop=int(required("AGENT_MAX_LOOP")),
            dashscope_api_key=required("DASHSCOPE_API_KEY"),
            dashscope_embedding_model=required("DASHSCOPE_EMBEDDING_MODEL"),
            dashscope_embedding_dimensions=int(
                os.environ.get("DASHSCOPE_EMBEDDING_DIMENSIONS", "1024"),
            ),
            batch_size=int(os.environ.get("LESSON3_BATCH_SIZE", "10")),
            request_interval_seconds=float(
                os.environ.get("LESSON3_REQUEST_INTERVAL_SECONDS", "0.2"),
            ),
            retry_attempts=int(os.environ.get("LESSON3_RETRY_ATTEMPTS", "3")),
            retry_backoff_seconds=float(
                os.environ.get("LESSON3_RETRY_BACKOFF_SECONDS", "1"),
            ),
            checkpoint_path=Path(
                os.environ.get(
                    "LESSON3_CHECKPOINT_PATH",
                    COURSE_ROOT / "runtime" / "index_checkpoint.sqlite3",
                ),
            ),
        )
