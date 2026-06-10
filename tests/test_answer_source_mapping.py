from uuid import uuid4

from app.api.routes.answers import build_citation, get_valid_source_numbers
from app.services.retrieval import RetrievedChunk


def make_chunk(filename: str = "test.txt") -> RetrievedChunk:
    return RetrievedChunk(
        document_id=uuid4(),
        document_filename=filename,
        chunk_id=uuid4(),
        chunk_index=0,
        content="Test content.",
        token_count=2,
        distance=0.25,
    )


def test_get_valid_source_numbers_filters_invalid_and_duplicates() -> None:
    chunks = [make_chunk("a.txt"), make_chunk("b.txt")]

    result = get_valid_source_numbers(
        used_source_numbers=[2, 2, 99, 0, -1, 1],
        chunks=chunks,
    )

    assert result == [2, 1]


def test_build_citation_includes_retrieval_scores() -> None:
    chunk = make_chunk("source.txt")

    citation = build_citation(source_number=1, chunk=chunk)

    assert citation.source_number == 1
    assert citation.document_filename == "source.txt"
    assert citation.distance == 0.25
    assert citation.similarity == 0.75
