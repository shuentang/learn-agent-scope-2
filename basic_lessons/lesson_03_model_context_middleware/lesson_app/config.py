"""真实 Model 实验的环境变量配置。"""

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]


def load_env_file(path: Path = PROJECT_ROOT / ".env") -> None:
    """加载 .env，不覆盖已存在的进程环境变量。"""
    if not path.is_file():
        raise FileNotFoundError(f"未找到配置文件：{path}")
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", maxsplit=1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"").strip("'"))


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f".env 缺少必填配置：{name}")
    return value


@dataclass(frozen=True)
class LiveModelSettings:
    """本课程真实 DeepSeek 与 DashScope 调用所需的配置。"""

    llm_url: str
    llm_api_key: str
    llm_model: str
    llm_timeout_seconds: float
    dashscope_api_key: str
    dashscope_url: str
    embedding_model: str
    tts_model: str
    tts_voice: str

    @classmethod
    def from_env(cls) -> "LiveModelSettings":
        load_env_file()
        return cls(
            llm_url=_required("LLM_URL"),
            llm_api_key=_required("LLM_API_KEY"),
            llm_model=_required("LLM_MODEL"),
            llm_timeout_seconds=float(_required("LLM_TIMEOUT_SECONDS")),
            dashscope_api_key=_required("DASHSCOPE_API_KEY"),
            dashscope_url=_required("DASHSCOPE_URL"),
            embedding_model=_required("DASHSCOPE_EMBEDDING_MODEL"),
            tts_model=_required("DASHSCOPE_TTS_MODEL"),
            tts_voice=_required("DASHSCOPE_TTS_VOICE"),
        )
