import asyncio

import numpy as np
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import EmbeddingService, create_app


class FakeModel:
    def __init__(self) -> None:
        self.calls = 0

    def encode(self, texts, **kwargs):
        self.calls += 1
        return {"dense_vecs": np.array([[1.0, 0.0] for _ in texts], dtype=np.float32)}


@pytest.fixture
def app():
    return create_app(EmbeddingService(FakeModel(), max_batch_size=2))


async def request(app, payload):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        return await client.post("/v1/embeddings", json=payload)


@pytest.mark.asyncio
async def test_normal_request_returns_normalized_float_vectors(app):
    async with app.router.lifespan_context(app):
        response = await request(app, {"model": "bge-m3", "input": ["a", "b"]})
    assert response.status_code == 200
    body = response.json()
    assert body["object"] == "list"
    assert body["data"][0]["embedding"] == [1.0, 0.0]
    assert body["usage"]["total_tokens"] == 2


@pytest.mark.asyncio
async def test_invalid_and_unsupported_requests_are_rejected(app):
    async with app.router.lifespan_context(app):
        assert (await request(app, {"model": "other", "input": "a"})).status_code == 404
        assert (await request(app, {"model": "bge-m3", "input": []})).status_code == 422
        assert (await request(app, {"model": "bge-m3", "input": ["a", "b", "c"]})).status_code == 400


@pytest.mark.asyncio
async def test_concurrent_requests_keep_response_isolation(app):
    async with app.router.lifespan_context(app):
        responses = await asyncio.gather(*(request(app, {"model": "bge-m3", "input": f"text-{i}"}) for i in range(8)))
    assert [response.json()["data"][0]["index"] for response in responses] == [0] * 8
    assert all(response.status_code == 200 for response in responses)
