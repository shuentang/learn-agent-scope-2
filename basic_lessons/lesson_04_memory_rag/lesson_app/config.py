"""第 4 课的本地配置；不记录任何密钥。"""
import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_EXCEL = Path(r"C:\Users\Administrator\Desktop\D01SAE数据\SAE的衍生品\OBDex-main\data\generic\sae_yaml_export.xlsx")
DEFAULT_MODEL = Path(r"D:\model\bge-m3")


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
    excel_path: Path
    model_path: Path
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

    @classmethod
    def from_env(cls) -> "Settings":
        load_env_file()
        return cls(
            excel_path=Path(os.environ.get("SAE_EXCEL_PATH", DEFAULT_EXCEL)),
            model_path=Path(os.environ.get("BGE_M3_PATH", DEFAULT_MODEL)),
            milvus_uri=required("MILVUS_URI"),
            milvus_token=required("MILVUS_TOKEN"),
            collection=os.environ.get("LESSON4_COLLECTION", "dtc_sae_lesson4_v1"),
            llm_url=required("LLM_URL"),
            llm_api_key=required("LLM_API_KEY"),
            llm_model=required("LLM_MODEL"),
            llm_timeout_seconds=float(required("LLM_TIMEOUT_SECONDS")),
            max_loop=int(required("AGENT_MAX_LOOP")),
            dashscope_api_key=required("DASHSCOPE_API_KEY"),
            dashscope_embedding_model=required("DASHSCOPE_EMBEDDING_MODEL"),
            dashscope_embedding_dimensions=int(os.environ.get("DASHSCOPE_EMBEDDING_DIMENSIONS", "1024")),
        )
