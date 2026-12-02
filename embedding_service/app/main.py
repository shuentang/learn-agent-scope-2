from __future__ import annotations

import asyncio
import base64
import os
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmbeddingRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    input: str | list[str]
    model: str = "bge-m3"
    encoding_format: Literal["float", "base64"] = "float"
    dimensions: int | None = Field(default=None, gt=0)
    user: str | None = None

    @field_validator("input")
    @classmethod
    def validate_input(cls, value: str | list[str]) -> str | list[str]:
        values = [value] if isinstance(value, str) else value
        if not values:
            raise ValueError("input must contain at least one string")
        if any(not isinstance(item, str) or not item.strip() for item in values):
            raise ValueError("input must contain non-empty strings")
        return value


class EmbeddingItem(BaseModel):
    object: Literal["embedding"] = "embedding"
    embedding: list[float] | str
    index: int


class Usage(BaseModel):
    prompt_tokens: int
    total_tokens: int


class EmbeddingResponse(BaseModel):
    object: Literal["list"] = "list"
    data: list[EmbeddingItem]
    model: str
    usage: Usage


@dataclass
class EmbeddingService:
    model: Any
    model_name: str = "bge-m3"
    max_batch_size: int = 64

    def __post_init__(self) -> None:
        self._lock = asyncio.Lock()

    async def encode(self, texts: list[str]) -> np.ndarray:
        if len(texts) > self.max_batch_size:
            raise ValueError(f"input batch size must be <= {self.max_batch_size}")
        async with self._lock:
            result = await asyncio.to_thread(
                self.model.encode,
                texts,
                batch_size=min(len(texts), self.max_batch_size),
                return_dense=True,
                return_sparse=False,
                return_colbert_vecs=False,
            )
        vectors = np.asarray(result["dense_vecs"], dtype=np.float32)
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)
        if vectors.shape[0] != len(texts):
            raise RuntimeError("embedding model returned an unexpected number of vectors")
        return vectors


def _load_model(model_path: str) -> Any:
    from FlagEmbedding import BGEM3FlagModel

    if not os.path.isdir(model_path):
        raise FileNotFoundError(f"model directory does not exist: {model_path}")
    return BGEM3FlagModel(
        model_path,
        normalize_embeddings=True,
        use_fp16=os.getenv("USE_FP16", "false").lower() == "true",
        devices=os.getenv("MODEL_DEVICE", "cpu"),
        batch_size=int(os.getenv("MODEL_BATCH_SIZE", "64")),
        passage_max_length=int(os.getenv("MODEL_MAX_LENGTH", "512")),
        return_dense=True,
        return_sparse=False,
        return_colbert_vecs=False,
    )


def _token_count(texts: list[str]) -> int:
    # OpenAI response usage is informational here. Exact tokenizer accounting is
    # model-specific, so use Unicode code points as a deterministic local count.
    return sum(len(text) for text in texts)


def _to_base64(vector: np.ndarray) -> str:
    return base64.b64encode(np.asarray(vector, dtype=np.float32).tobytes()).decode("ascii")


def create_app(service: EmbeddingService | None = None) -> FastAPI:
    model_path = os.getenv("MODEL_PATH", "/models/bge-m3")
    api_key = os.getenv("EMBEDDING_API_KEY")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.embedding_service = service or EmbeddingService(
            _load_model(model_path),
            model_name=os.getenv("MODEL_NAME", "bge-m3"),
            max_batch_size=int(os.getenv("MAX_BATCH_SIZE", "64")),
        )
        yield

    app = FastAPI(title="Local BGE-M3 Embeddings", version="1.0.0", lifespan=lifespan)

    def check_auth(authorization: str | None) -> None:
        if api_key and authorization != f"Bearer {api_key}":
            raise HTTPException(status_code=401, detail="invalid or missing API key")

    @app.get("/healthz")
    async def healthz(request: Request) -> dict[str, str]:
        loaded = hasattr(request.app.state, "embedding_service")
        return {"status": "ok" if loaded else "starting", "model": os.getenv("MODEL_NAME", "bge-m3")}

    @app.get("/v1/models")
    async def models(request: Request, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        check_auth(authorization)
        service_obj: EmbeddingService = request.app.state.embedding_service
        return {"object": "list", "data": [{"id": service_obj.model_name, "object": "model", "owned_by": "local"}]}

    @app.post("/v1/embeddings", response_model=EmbeddingResponse)
    async def embeddings(
        payload: EmbeddingRequest,
        request: Request,
        authorization: str | None = Header(default=None),
    ) -> EmbeddingResponse:
        check_auth(authorization)
        service_obj: EmbeddingService = request.app.state.embedding_service
        if payload.model != service_obj.model_name:
            raise HTTPException(status_code=404, detail=f"model not found: {payload.model}")
        if payload.dimensions is not None:
            raise HTTPException(status_code=400, detail="dimensions is not supported by bge-m3")
        texts = [payload.input] if isinstance(payload.input, str) else payload.input
        started = time.perf_counter()
        try:
            vectors = await service_obj.encode(texts)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail="embedding inference failed") from exc
        response_data: list[EmbeddingItem] = []
        for index, vector in enumerate(vectors):
            value: list[float] | str
            value = _to_base64(vector) if payload.encoding_format == "base64" else vector.tolist()
            response_data.append(EmbeddingItem(embedding=value, index=index))
        _ = time.perf_counter() - started
        return EmbeddingResponse(
            data=response_data,
            model=service_obj.model_name,
            usage=Usage(prompt_tokens=_token_count(texts), total_tokens=_token_count(texts)),
        )

    return app


app = create_app()
