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
