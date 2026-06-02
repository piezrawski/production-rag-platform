from hashlib import sha256
from typing import Protocol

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


def get_embedding_provider() -> EmbeddingProvider:
    return DeterministicHashEmbeddingProvider()
