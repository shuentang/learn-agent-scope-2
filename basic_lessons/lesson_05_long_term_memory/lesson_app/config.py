"""第 5 课配置；密钥只从项目 .env 读取。"""
import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
LESSON_ROOT = Path(__file__).resolve().parents[1]


def load_env_file(path: Path = PROJECT_ROOT / ".env") -> None:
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
    memory_dir: Path
    collection: str
    llm_url: str
    llm_api_key: str
    llm_model: str
    llm_timeout_seconds: float
    max_loop: int
    dashscope_api_key: str
    dashscope_embedding_model: str
    dashscope_embedding_dimensions: int

    @classmethod
    def from_env(cls) -> "Settings":
        load_env_file()
        return cls(
            memory_dir=Path(os.environ.get("LESSON5_MEMORY_DIR", LESSON_ROOT / ".mem0")),
            collection=os.environ.get("LESSON5_MEMORY_COLLECTION", "lesson5_user_memory_v1"),
            llm_url=required("LLM_URL"),
            llm_api_key=required("LLM_API_KEY"),
            llm_model=required("LLM_MODEL"),
            llm_timeout_seconds=float(required("LLM_TIMEOUT_SECONDS")),
            max_loop=int(required("AGENT_MAX_LOOP")),
            dashscope_api_key=required("DASHSCOPE_API_KEY"),
            dashscope_embedding_model=required("DASHSCOPE_EMBEDDING_MODEL"),
            dashscope_embedding_dimensions=int(os.environ.get("DASHSCOPE_EMBEDDING_DIMENSIONS", "1024")),
        )
