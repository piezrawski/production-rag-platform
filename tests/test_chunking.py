import pytest

from app.services.chunking import split_text_into_chunks


def test_split_text_into_single_chunk_for_short_text() -> None:
    chunks = split_text_into_chunks("This is a short document.", max_chars=1000)

    assert len(chunks) == 1
    assert chunks[0].index == 0
    assert chunks[0].content == "This is a short document."
    assert chunks[0].token_count == 5


def test_split_text_into_multiple_chunks_with_overlap() -> None:
    text = "a" * 1200

    chunks = split_text_into_chunks(text, max_chars=1000, overlap_chars=100)

    assert len(chunks) == 2
    assert chunks[0].index == 0
    assert chunks[1].index == 1
    assert len(chunks[0].content) == 1000
    assert len(chunks[1].content) == 300


def test_returns_empty_list_for_blank_text() -> None:
    chunks = split_text_into_chunks("   \n\n   ")

    assert chunks == []


def test_rejects_invalid_chunk_settings() -> None:
    with pytest.raises(ValueError):
        split_text_into_chunks("hello", max_chars=0)

    with pytest.raises(ValueError):
        split_text_into_chunks("hello", max_chars=100, overlap_chars=100)
