from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.search import SearchRequest, SearchResultResponse
from app.services.retrieval import retrieve_chunks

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

    chunks = retrieve_chunks(
        retrieval_mode=request.retrieval_mode,
        query=query,
        db=db,
        top_k=request.top_k,
        max_distance=request.max_distance,
    )

    return [
        SearchResultResponse(
            document_id=chunk.document_id,
            document_filename=chunk.document_filename,
            chunk_id=chunk.chunk_id,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            token_count=chunk.token_count,
            distance=chunk.distance,
            similarity=chunk.similarity,
            retrieval_score=chunk.retrieval_score,
            keyword_rank=chunk.keyword_rank,
        )
        for chunk in chunks
    ]
