from hashlib import sha256
from typing import Protocol

from openai import OpenAI

from app.core.config import get_settings
from app.core.embeddings import EMBEDDING_DIMENSIONS


class EmbeddingProvider(Protocol):
    def embed_text(self, text: str) -> list[float]:
        pass


class DeterministicHashEmbeddingProvider:
    """
    Deterministic local embedding provider used for development and tests.

    This is not semantically meaningful. It exists to test the application flow:
    text -> embedding -> database vector column.
    """

    def embed_text(self, text: str) -> list[float]:
        normalized_text = text.strip()

        if not normalized_text:
            raise ValueError("Cannot embed empty text")

        values: list[float] = []

        counter = 0
        while len(values) < EMBEDDING_DIMENSIONS:
            digest = sha256(f"{normalized_text}:{counter}".encode()).digest()

            for byte in digest:
                values.append((byte / 255.0) * 2.0 - 1.0)

                if len(values) == EMBEDDING_DIMENSIONS:
                    break

            counter += 1

        return values


class OpenAIEmbeddingProvider:
    def __init__(
        self, api_key: str | None, model: str, dimensions: int = EMBEDDING_DIMENSIONS
    ) -> None:

        if not api_key:
            raise ValueError("API key is required for OpenAIEmbeddingProvider")

        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.dimensions = dimensions

    def embed_text(self, text: str) -> list[float]:
        normalized_text = text.strip()

        if not normalized_text:
            raise ValueError("Cannot embed empty text")

        response = self.client.embeddings.create(
            model=self.model,
            input=normalized_text,
            dimensions=self.dimensions,
        )

        embedding = list(response.data[0].embedding)

        if len(embedding) != self.dimensions:
            raise ValueError(
                f"Received embedding of incorrect dimensions: expected {self.dimensions}, "
                f"got {len(embedding)}"
            )

        return embedding


def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()

    if settings.embedding_provider == "hash":
        return DeterministicHashEmbeddingProvider()

    if settings.embedding_provider == "openai":
        return OpenAIEmbeddingProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_embedding_model,
        )

    raise ValueError(f"Unsupported embedding provider: {settings.embedding_provider}")
