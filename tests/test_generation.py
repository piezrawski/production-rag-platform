from uuid import uuid4

import pytest

from app.services.generation import FakeGenerationProvider, build_context
from app.services.retrieval import RetrievedChunk


def make_retrieved_chunk(content: str = "Test context.") -> RetrievedChunk:
    return RetrievedChunk(
        document_id=uuid4(),
        document_filename="test.txt",
        chunk_id=uuid4(),
        chunk_index=0,
        content=content,
        token_count=2,
        distance=0.1,
    )


def test_fake_generation_provider_returns_structured_answer() -> None:
    provider = FakeGenerationProvider()
    chunk = make_retrieved_chunk("Customers can return products within 30 days.")

    generated = provider.generate_answer(
        question="What is the return period?",
        chunks=[chunk],
    )

    assert generated.is_answerable is True
    assert "Customers can return products within 30 days." in generated.answer
    assert generated.used_source_numbers == [1]
    assert generated.confidence == 1.0
    assert generated.reasoning_summary


def test_fake_generation_provider_rejects_empty_context() -> None:
    provider = FakeGenerationProvider()

    with pytest.raises(ValueError):
        provider.generate_answer(question="Question?", chunks=[])


def test_build_context_includes_source_markers() -> None:
    chunk = make_retrieved_chunk("Important context.")

    context = build_context([chunk])

    assert "[source:1]" in context
    assert "document=test.txt" in context
    assert "chunk_index=0" in context
    assert "Important context." in context
