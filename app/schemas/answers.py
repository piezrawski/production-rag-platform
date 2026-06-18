from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class AnswerRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=5, le=20)
    max_distance: float | None = Field(default=0.8, ge=0.0, le=2.0)
    retrieval_mode: Literal["vector", "hybrid"] = "vector"


class AnswerCitationResponse(BaseModel):
    source_number: int
    document_id: UUID
    document_filename: str
    chunk_id: UUID
    chunk_index: int
    distance: float
    similarity: float


class AnswerResponse(BaseModel):
    answer: str | None
    citations: list[AnswerCitationResponse]
    retrieved_chunks: int
    used_chunks: int
    fallback_reason: str | None
    confidence: float | None
    reasoning_summary: str | None
