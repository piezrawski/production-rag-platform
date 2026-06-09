from typing import Protocol

from openai import OpenAI

from app.core.config import get_settings
from app.services.retrieval import RetrievedChunk


class GenerationProvider(Protocol):
    def generate_answer(self, question: str, chunks: list[RetrievedChunk]) -> str: ...


class FakeGenerationProvider:
    def generate_answer(self, question: str, chunks: list[RetrievedChunk]) -> str:
        if not chunks:
            raise ValueError("Cannot generate answer without context chunks")

        return f"Based on the provided context, the answer is: {chunks[0].content}"


class OpenAIGenerationProvider:
    def __init__(self, api_key: str | None, model: str) -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required when GENERATION_PROVIDER=openai")

        self.client = OpenAI(api_key=api_key)
        self.model = model

    def generate_answer(self, question: str, chunks: list[RetrievedChunk]) -> str:
        if not chunks:
            raise ValueError("Cannot generate answer without context chunks")

        context = build_context(chunks)

        response = self.client.responses.create(
            model=self.model,
            instructions=(
                "You are a grounded RAG answer generator. "
                "Answer only using the provided context. "
                "If the context does not contain the answer, "
                "say that the provided context is insufficient. "
                "Do not use outside knowledge. "
                "Keep the answer concise."
            ),
            input=(f"Question:\n{question}\n\nContext:\n{context}\n\nAnswer:"),
        )

        answer = response.output_text.strip()

        if not answer:
            raise ValueError("OpenAI returned an empty answer")

        return answer


def build_context(chunks: list[RetrievedChunk]) -> str:
    return "\n\n".join(
        (
            f"[source:{index}] "
            f"document={chunk.document_filename} "
            f"chunk_index={chunk.chunk_index}\n"
            f"{chunk.content}"
        )
        for index, chunk in enumerate(chunks, start=1)
    )


def get_generation_provider() -> GenerationProvider:
    settings = get_settings()

    if settings.generation_provider == "fake":
        return FakeGenerationProvider()

    if settings.generation_provider == "openai":
        return OpenAIGenerationProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_generation_model,
        )

    raise ValueError(f"Unsupported generation provider: {settings.generation_provider}")
