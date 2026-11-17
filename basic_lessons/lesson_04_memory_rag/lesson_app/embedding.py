"""将本地 BGE-M3 适配为 AgentScope EmbeddingModelBase。"""
import asyncio
from typing import Any

from agentscope.credential import CredentialBase
from agentscope.embedding import EmbeddingModelBase, EmbeddingResponse, EmbeddingUsage


class BgeM3Embedding(EmbeddingModelBase[str]):
    def __init__(self, model_path: str, batch_size: int = 32) -> None:
        import torch
        from sentence_transformers import SentenceTransformer

        if not torch.cuda.is_available():
            raise RuntimeError("未检测到可用 CUDA；本课不自动回退到 CPU。")
        self._model = SentenceTransformer(model_path, device="cuda")
        dimensions = self._model.get_sentence_embedding_dimension()
        if not dimensions:
            raise RuntimeError("无法从 BGE-M3 读取向量维度。")
        super().__init__(
            credential=CredentialBase(name="local-bge-m3"),
            model=model_path,
            dimensions=dimensions,
            parameters=None,
            context_size=8192,
            batch_size=batch_size,
            max_retries=0,
            retry_delay=0,
        )

    async def _call_api(self, inputs: list[Any], **kwargs: Any) -> EmbeddingResponse:
        vectors = await asyncio.to_thread(
            self._model.encode,
            [str(item) for item in inputs],
            batch_size=self.batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return EmbeddingResponse(
            embeddings=vectors.tolist(),
            usage=EmbeddingUsage(tokens=None, time=None),
        )
