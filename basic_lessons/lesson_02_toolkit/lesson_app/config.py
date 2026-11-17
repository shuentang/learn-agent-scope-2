"""模块 2 使用的真实模型配置。"""

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]


def load_env_file(path: Path) -> None:
    """读取项目根目录 .env，保留已有进程环境变量。"""
    if not path.is_file():
        raise FileNotFoundError(f"未找到配置文件：{path}")
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", maxsplit=1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f".env 缺少必填配置：{name}")
    return value


@dataclass(frozen=True)
class DeepSeekSettings:
    """DeepSeekChatModel 所需的配置。"""

    base_url: str
    api_key: str
    model: str
    timeout_seconds: float
    max_loop: int

    @classmethod
    def from_env(cls, env_path: Path = PROJECT_ROOT / ".env") -> "DeepSeekSettings":
        load_env_file(env_path)
        return cls(
            base_url=_required("LLM_URL"),
            api_key=_required("LLM_API_KEY"),
            model=_required("LLM_MODEL"),
            timeout_seconds=float(_required("LLM_TIMEOUT_SECONDS")),
            max_loop=int(_required("AGENT_MAX_LOOP")),
        )
