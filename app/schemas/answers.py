from uuid import UUID

from pydantic import BaseModel, Field


class AnswerRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=5, le=20)
    max_distance: float | None = Field(default=0.8, ge=0.0, le=2.0)


class AnswerCitationResponse(BaseModel):
    document_id: UUID
    document_filename: str
    chunk_id: UUID
    chunk_index: int


class AnswerResponse(BaseModel):
    answer: str | None
    citations: list[AnswerCitationResponse]
    used_chunks: int
    fallback_reason: str | None
    confidence: float | None
    reasoning_summary: str | None
