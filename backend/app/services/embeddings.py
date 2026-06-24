"""Pluggable embeddings (ADR-0005).

`voyage` is the default in production; `openai` is a drop-in; `fake` is a
deterministic, offline provider (hashing-based) so retrieval, the pipeline, and
the test suite run with no network and no keys. All providers return unit-norm
vectors of `settings.embeddings_dimensions` so cosine search is consistent.
"""

from __future__ import annotations

import hashlib
import math
from typing import Protocol

from app.core.config import settings


class EmbeddingsProvider(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...

    @property
    def model(self) -> str: ...


def _normalise(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


class FakeEmbeddings:
    """Deterministic hash-based embeddings. Same text → same vector, every run.

    Not semantically meaningful, but stable and offline — perfect for dev/CI and
    for keeping tests reproducible.
    """

    def __init__(self, dims: int) -> None:
        self._dims = dims

    @property
    def model(self) -> str:
        return f"fake-{self._dims}"

    def embed(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for text in texts:
            vec = [0.0] * self._dims
            for token in text.lower().split():
                h = int(hashlib.sha256(token.encode()).hexdigest(), 16)
                idx = h % self._dims
                sign = 1.0 if (h >> 8) & 1 else -1.0
                vec[idx] += sign
            out.append(_normalise(vec))
        return out


class VoyageEmbeddings:  # pragma: no cover - requires network/key
    def __init__(self, model: str, api_key: str, dims: int) -> None:
        import voyageai

        self._client = voyageai.Client(api_key=api_key)
        self._model = model
        self._dims = dims

    @property
    def model(self) -> str:
        return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self._client.embed(texts, model=self._model, input_type="document")
        return [_normalise(e) for e in resp.embeddings]


class OpenAIEmbeddings:  # pragma: no cover - requires network/key
    def __init__(self, model: str, api_key: str, dims: int) -> None:
        from openai import OpenAI

        self._client = OpenAI(api_key=api_key)
        self._model = model
        self._dims = dims

    @property
    def model(self) -> str:
        return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self._client.embeddings.create(model=self._model, input=texts)
        return [_normalise(d.embedding) for d in resp.data]


_provider: EmbeddingsProvider | None = None


def get_embeddings_provider() -> EmbeddingsProvider:
    global _provider
    if _provider is not None:
        return _provider

    name = settings.embeddings_provider.lower()
    dims = settings.embeddings_dimensions
    if name == "voyage" and settings.voyage_api_key:
        _provider = VoyageEmbeddings(settings.embeddings_model, settings.voyage_api_key, dims)
    elif name == "openai" and settings.openai_api_key:
        _provider = OpenAIEmbeddings(settings.embeddings_model, settings.openai_api_key, dims)
    else:
        # Default/fallback: deterministic offline provider.
        _provider = FakeEmbeddings(dims)
    return _provider


def cosine_similarity(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))  # inputs are unit-norm
