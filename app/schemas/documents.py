from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class DocumentUploadResponse(BaseModel):
    id: UUID
    filename: str
    content_type: str
    file_size_bytes: int
    content_sha256: str
    status: str
    chunk_count: int


class DocumentSummaryResponse(BaseModel):
    id: UUID
    filename: str
    content_type: str
    file_size_bytes: int
    content_sha256: str
    status: str
    created_at: datetime
    updated_at: datetime
    chunk_count: int


class DocumentDetailResponse(BaseModel):
    id: UUID
    filename: str
    content_type: str
    file_size_bytes: int
    content_sha256: str
    source_type: str
    status: str
    created_at: datetime
    updated_at: datetime
    chunk_count: int


class DocumentChunkResponse(BaseModel):
    id: UUID
    document_id: UUID
    chunk_index: int
    content: str
    token_count: int | None
    chunk_metadata: dict
    created_at: datetime
