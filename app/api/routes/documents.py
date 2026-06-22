from hashlib import sha256
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.embeddings import EMBEDDING_DIMENSIONS
from app.db.models import Document, DocumentChunk
from app.db.session import get_db
from app.schemas.documents import (
    DocumentChunkResponse,
    DocumentDetailResponse,
    DocumentSummaryResponse,
    DocumentUploadResponse,
)
from app.services.chunking import split_text_into_chunks
from app.services.embeddings import get_embedding_provider
from app.services.text_extraction import TextExtractionError, extract_text_from_upload

router = APIRouter(prefix="/documents", tags=["documents"])


def get_document_or_404(document_id: UUID, db: Session) -> Document:
    document = db.get(Document, document_id)

    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )

    return document


MAX_UPLOAD_SIZE_BYTES = 2 * 1024 * 1024
ALLOWED_EXTENSIONS = {".txt", ".pdf"}
ALLOWED_CONTENT_TYPES = {"text/plain", "application/pdf"}


@router.post("", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: Annotated[UploadFile, File(...)],
    db: Annotated[Session, Depends(get_db)],
) -> DocumentUploadResponse:
    filename = file.filename or ""

    if Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only {', '.join(ALLOWED_EXTENSIONS)} files \
            are supported at this stage.",
        )

    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Only {', '.join(ALLOWED_CONTENT_TYPES)} content types \
            are supported at this stage.",
        )

    content = await file.read()

    if len(content) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File is too large. Maximum size is 2 MB.",
        )

    try:
        extracted = extract_text_from_upload(
            filename=filename,
            content_type=file.content_type,
            content=content,
        )
    except TextExtractionError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    text = extracted.text

    chunks = split_text_into_chunks(text)

    if not chunks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must contain non-empty text.",
        )

    settings = get_settings()
    embedding_provider = get_embedding_provider()

    document = Document(
        filename=filename,
        content_type=file.content_type,
        file_size_bytes=len(content),
        content_sha256=sha256(content).hexdigest(),
        source_type="upload",
        status="processed",
    )

    for chunk in chunks:
        document.chunks.append(
            DocumentChunk(
                chunk_index=chunk.index,
                content=chunk.content,
                token_count=chunk.token_count,
                chunk_metadata={
                    "strategy": "fixed_char_overlap",
                    "max_chars": 1000,
                    "overlap_chars": 150,
                    "extraction_method": extracted.extraction_method,
                    "embedding_provider": settings.embedding_provider,
                    "embedding_model": settings.openai_embedding_model
                    if settings.embedding_provider == "openai"
                    else "deterministic-hash",
                    "embedding_dimensions": EMBEDDING_DIMENSIONS,
                },
                embedding=embedding_provider.embed_text(chunk.content),
            )
        )

    db.add(document)
    db.commit()
    db.refresh(document)

    return DocumentUploadResponse(
        id=document.id,
        filename=document.filename,
        content_type=document.content_type,
        file_size_bytes=document.file_size_bytes,
        content_sha256=document.content_sha256,
        status=document.status,
        chunk_count=len(document.chunks),
    )


@router.get("", response_model=list[DocumentSummaryResponse])
def list_documents(
    db: Annotated[Session, Depends(get_db)],
    limit: int = 50,
    offset: int = 0,
) -> list[DocumentSummaryResponse]:
    stmt = (
        select(Document, func.count(DocumentChunk.id).label("chunk_count"))
        .outerjoin(DocumentChunk)
        .group_by(Document.id)
        .order_by(Document.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    rows = db.execute(stmt).all()

    return [
        DocumentSummaryResponse(
            id=document.id,
            filename=document.filename,
            content_type=document.content_type,
            file_size_bytes=document.file_size_bytes,
            content_sha256=document.content_sha256,
            status=document.status,
            created_at=document.created_at,
            updated_at=document.updated_at,
            chunk_count=chunk_count,
        )
        for document, chunk_count in rows
    ]


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
) -> DocumentDetailResponse:
    document = get_document_or_404(document_id, db)

    chunk_count = db.scalar(
        select(func.count(DocumentChunk.id)).where(DocumentChunk.document_id == document.id)
    )

    return DocumentDetailResponse(
        id=document.id,
        filename=document.filename,
        content_type=document.content_type,
        file_size_bytes=document.file_size_bytes,
        content_sha256=document.content_sha256,
        source_type=document.source_type,
        status=document.status,
        created_at=document.created_at,
        updated_at=document.updated_at,
        chunk_count=chunk_count or 0,
    )


@router.get("/{document_id}/chunks", response_model=list[DocumentChunkResponse])
def list_document_chunks(
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
) -> list[DocumentChunkResponse]:
    document = get_document_or_404(document_id, db)

    chunks = db.scalars(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document.id)
        .order_by(DocumentChunk.chunk_index)
    ).all()

    return [
        DocumentChunkResponse(
            id=chunk.id,
            document_id=chunk.document_id,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            token_count=chunk.token_count,
            chunk_metadata=chunk.chunk_metadata,
            created_at=chunk.created_at,
        )
        for chunk in chunks
    ]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
) -> None:
    document = get_document_or_404(document_id, db)
    db.delete(document)
    db.commit()
