from dataclasses import dataclass


@dataclass(frozen=True)
class TextChunk:
    index: int
    content: str
    token_count: int


def estimate_token_count(text: str) -> int:
    return len(text.split())


def split_text_into_chunks(
    text: str,
    max_chars: int = 1000,
    overlap_chars: int = 150,
) -> list[TextChunk]:
    normalized_text = text.replace("\r\n", "\n").replace("\r", "\n").strip()

    if not normalized_text:
        return []

    if max_chars <= 0:
        raise ValueError("max_chars must be greater than 0")

    if overlap_chars < 0:
        raise ValueError("overlap_chars cannot be negative")

    if overlap_chars >= max_chars:
        raise ValueError("overlap_chars must be smaller than max_chars")

    chunks: list[str] = []
    start = 0

    while start < len(normalized_text):
        end = min(start + max_chars, len(normalized_text))
        chunk = normalized_text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(normalized_text):
            break

        start = end - overlap_chars

    return [
        TextChunk(
            index=index,
            content=chunk,
            token_count=estimate_token_count(chunk),
        )
        for index, chunk in enumerate(chunks)
    ]
