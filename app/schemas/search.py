from uuid import UUID

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResultResponse(BaseModel):
    document_id: UUID
    document_filename: str
    chunk_id: UUID
    chunk_index: int
    content: str
    token_count: int | None
    distance: float
