"""
Embedding Client
================

OpenAI-compatible embedding client with batch processing and retry.
Works with OpenAI, Azure, Ollama, Jina, and any compatible endpoint.
"""

from __future__ import annotations

import asyncio
import logging
import time
from functools import lru_cache
from typing import Any

from openai import AsyncOpenAI

from agent.config.settings import settings

logger = logging.getLogger(__name__)


class EmbeddingClient:
    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        batch_size: int | None = None,
        batch_delay: float = 0.1,
        max_retries: int = 5,
    ) -> None:
        self.model = model or settings.embedding_model
        self.batch_size = batch_size or settings.embedding_batch_size
        self.batch_delay = batch_delay
        self.max_retries = max_retries
        self._client = AsyncOpenAI(
            api_key=api_key or settings.embedding_api_key or "sk-placeholder",
            base_url=base_url or settings.embedding_base_url,
        )

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts, processing in batches."""
        all_embeddings: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i : i + self.batch_size]
            embeddings = await self._embed_batch_with_retry(batch)
            all_embeddings.extend(embeddings)
            if i + self.batch_size < len(texts):
                await asyncio.sleep(self.batch_delay)
        return all_embeddings

    async def embed_single(self, text: str) -> list[float]:
        results = await self.embed([text])
        return results[0]

    async def _embed_batch_with_retry(self, texts: list[str]) -> list[list[float]]:
        delay = 1.0
        last_exc: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                response = await self._client.embeddings.create(
                    model=self.model,
                    input=texts,
                )
                return [item.embedding for item in response.data]
            except Exception as exc:
                last_exc = exc
                logger.warning("Embedding attempt %d failed: %s", attempt + 1, exc)
                await asyncio.sleep(delay)
                delay = min(delay * 2, 30)
        raise RuntimeError(f"Embedding failed after {self.max_retries} attempts") from last_exc


@lru_cache(maxsize=1)
def get_embedding_client() -> EmbeddingClient:
    return EmbeddingClient()
