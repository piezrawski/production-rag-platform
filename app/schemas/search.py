from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)
    max_distance: float | None = Field(default=None, ge=0.0, le=2.0)
    retrieval_mode: Literal["vector", "hybrid"] = "vector"


class SearchResultResponse(BaseModel):
    document_id: UUID
    document_filename: str
    chunk_id: UUID
    chunk_index: int
    content: str
    token_count: int | None
    distance: float
    similarity: float  # 1.0 - distance
    retrieval_score: float | None = None
    keyword_rank: float | None = None
