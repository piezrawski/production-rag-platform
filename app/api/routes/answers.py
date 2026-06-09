from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.answers import (
    AnswerCitationResponse,
    AnswerRequest,
    AnswerResponse,
)
from app.services.generation import get_generation_provider
from app.services.retrieval import retrieve_chunks

router = APIRouter(prefix="/answers", tags=["answers"])


@router.post("", response_model=AnswerResponse)
def answer_question(
    request: AnswerRequest,
    db: Annotated[Session, Depends(get_db)],
) -> AnswerResponse:
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question must contain non-empty text.",
        )

    chunks = retrieve_chunks(
        query=question,
        db=db,
        top_k=request.top_k,
        max_distance=request.max_distance,
    )

    if not chunks:
        return AnswerResponse(
            answer=None,
            citations=[],
            used_chunks=0,
            fallback_reason="No sufficiently relevant context was found.",
        )

    generation_provider = get_generation_provider()
    answer = generation_provider.generate_answer(question=question, chunks=chunks)

    return AnswerResponse(
        answer=answer,
        citations=[
            AnswerCitationResponse(
                document_id=chunk.document_id,
                document_filename=chunk.document_filename,
                chunk_id=chunk.chunk_id,
                chunk_index=chunk.chunk_index,
            )
            for chunk in chunks
        ],
        used_chunks=len(chunks),
        fallback_reason=None,
    )
