import pytest

from app.core.embeddings import EMBEDDING_DIMENSIONS
from app.services.embeddings import DeterministicHashEmbeddingProvider


def test_hash_embedding_provider_returns_expected_dimensions() -> None:
    provider = DeterministicHashEmbeddingProvider()

    embedding = provider.embed_text("This is a test chunk.")

    assert len(embedding) == EMBEDDING_DIMENSIONS
    assert all(isinstance(value, float) for value in embedding)


def test_hash_embedding_provider_is_deterministic() -> None:
    provider = DeterministicHashEmbeddingProvider()

    first = provider.embed_text("Same text")
    second = provider.embed_text("Same text")

    assert first == second


def test_hash_embedding_provider_rejects_empty_text() -> None:
    provider = DeterministicHashEmbeddingProvider()

    with pytest.raises(ValueError):
        provider.embed_text("   ")
