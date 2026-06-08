from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentChunk
from app.db.session import get_db
from app.schemas.search import SearchRequest, SearchResultResponse
from app.services.embeddings import get_embedding_provider

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=list[SearchResultResponse])
def search_chunks(
    request: SearchRequest,
    db: Annotated[Session, Depends(get_db)],
) -> list[SearchResultResponse]:
    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query must contain non-empty text.",
        )

    embedding_provider = get_embedding_provider()
    query_embedding = embedding_provider.embed_text(query)

    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    stmt = (
        select(DocumentChunk, Document, distance.label("distance"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(DocumentChunk.embedding.is_not(None))
    )

    if request.max_distance is not None:
        stmt = stmt.where(distance <= request.max_distance)

    stmt = stmt.order_by(distance).limit(request.top_k)

    rows = db.execute(stmt).all()

    return [
        SearchResultResponse(
            document_id=document.id,
            document_filename=document.filename,
            chunk_id=chunk.id,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            token_count=chunk.token_count,
            distance=float(result_distance),
            similarity=1.0 - float(result_distance),
        )
        for chunk, document, result_distance in rows
    ]
