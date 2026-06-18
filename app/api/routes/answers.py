import logging
from time import perf_counter
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import log_event
from app.core.request_context import get_request_id
from app.db.session import get_db
from app.schemas.answers import (
    AnswerCitationResponse,
    AnswerRequest,
    AnswerResponse,
)
from app.services.generation import get_generation_provider
from app.services.retrieval import RetrievedChunk, retrieve_chunks

router = APIRouter(prefix="/answers", tags=["answers"])

logger = logging.getLogger(__name__)


@router.post("", response_model=AnswerResponse)
def answer_question(
    request: AnswerRequest,
    db: Annotated[Session, Depends(get_db)],
) -> AnswerResponse:
    question = request.question.strip()

    started_at = perf_counter()
    settings = get_settings()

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
        log_event(
            logger,
            "rag_answer_fallback",
            request_id=get_request_id(),
            reason="no_relevant_context",
            retrieval_mode=request.retrieval_mode,
            top_k=request.top_k,
            max_distance=request.max_distance,
            retrieved_chunks=0,
            used_chunks=0,
            embedding_provider=settings.embedding_provider,
            generation_provider=settings.generation_provider,
            duration_ms=round((perf_counter() - started_at) * 1000, 2),
        )
        return AnswerResponse(
            answer=None,
            citations=[],
            retrieved_chunks=0,
            used_chunks=0,
            fallback_reason="No sufficiently relevant context was found.",
            confidence=None,
            reasoning_summary=None,
        )

    generation_provider = get_generation_provider()
    generated = generation_provider.generate_answer(question=question, chunks=chunks)

    valid_source_numbers = get_valid_source_numbers(
        used_source_numbers=generated.used_source_numbers,
        chunks=chunks,
    )

    answer_text = generated.answer.strip()

    if not generated.is_answerable:
        log_event(
            logger,
            "rag_answer_fallback",
            request_id=get_request_id(),
            reason="model_marked_unanswerable",
            retrieval_mode=request.retrieval_mode,
            top_k=request.top_k,
            max_distance=request.max_distance,
            retrieved_chunks=len(chunks),
            used_chunks=0,
            embedding_provider=settings.embedding_provider,
            generation_provider=settings.generation_provider,
            confidence=generated.confidence,
            duration_ms=round((perf_counter() - started_at) * 1000, 2),
        )
        return AnswerResponse(
            answer=None,
            citations=[],
            retrieved_chunks=len(chunks),
            used_chunks=0,
            fallback_reason="The retrieved context was insufficient to answer the question.",
            confidence=generated.confidence,
            reasoning_summary=generated.reasoning_summary,
        )

    if not answer_text:
        log_event(
            logger,
            "rag_answer_fallback",
            request_id=get_request_id(),
            reason="empty_model_answer",
            retrieval_mode=request.retrieval_mode,
            top_k=request.top_k,
            max_distance=request.max_distance,
            retrieved_chunks=len(chunks),
            used_chunks=0,
            embedding_provider=settings.embedding_provider,
            generation_provider=settings.generation_provider,
            confidence=generated.confidence,
            duration_ms=round((perf_counter() - started_at) * 1000, 2),
        )
        return AnswerResponse(
            answer=None,
            citations=[],
            retrieved_chunks=len(chunks),
            used_chunks=0,
            fallback_reason="The model returned an empty answer.",
            confidence=generated.confidence,
            reasoning_summary=generated.reasoning_summary,
        )

    if not valid_source_numbers:
        log_event(
            logger,
            "rag_answer_fallback",
            request_id=get_request_id(),
            reason="no_valid_citations",
            retrieval_mode=request.retrieval_mode,
            top_k=request.top_k,
            max_distance=request.max_distance,
            retrieved_chunks=len(chunks),
            used_chunks=0,
            embedding_provider=settings.embedding_provider,
            generation_provider=settings.generation_provider,
            confidence=generated.confidence,
            duration_ms=round((perf_counter() - started_at) * 1000, 2),
        )
        return AnswerResponse(
            answer=None,
            citations=[],
            retrieved_chunks=len(chunks),
            used_chunks=0,
            fallback_reason="The model did not cite any valid retrieved source.",
            confidence=generated.confidence,
            reasoning_summary=generated.reasoning_summary,
        )

    cited_chunks = [chunks[source_number - 1] for source_number in valid_source_numbers]
    log_event(
        logger,
        "rag_answer_completed",
        request_id=get_request_id(),
        retrieval_mode=request.retrieval_mode,
        top_k=request.top_k,
        max_distance=request.max_distance,
        retrieved_chunks=len(chunks),
        used_chunks=len(cited_chunks),
        embedding_provider=settings.embedding_provider,
        generation_provider=settings.generation_provider,
        confidence=generated.confidence,
        min_citation_distance=min(chunk.distance for chunk in cited_chunks),
        max_citation_distance=max(chunk.distance for chunk in cited_chunks),
        duration_ms=round((perf_counter() - started_at) * 1000, 2),
    )
    return AnswerResponse(
        answer=answer_text,
        citations=[
            build_citation(source_number=source_number, chunk=chunk)
            for source_number, chunk in zip(valid_source_numbers, cited_chunks, strict=True)
        ],
        retrieved_chunks=len(chunks),
        used_chunks=len(cited_chunks),
        fallback_reason=None,
        confidence=generated.confidence,
        reasoning_summary=generated.reasoning_summary,
    )


def get_valid_source_numbers(
    used_source_numbers: list[int],
    chunks: list[RetrievedChunk],
) -> list[int]:
    seen: set[int] = set()
    valid_source_numbers: list[int] = []

    for source_number in used_source_numbers:
        if source_number in seen:
            continue

        if 1 <= source_number <= len(chunks):
            valid_source_numbers.append(source_number)
            seen.add(source_number)

    return valid_source_numbers


def build_citation(source_number: int, chunk: RetrievedChunk) -> AnswerCitationResponse:
    return AnswerCitationResponse(
        source_number=source_number,
        document_id=chunk.document_id,
        document_filename=chunk.document_filename,
        chunk_id=chunk.chunk_id,
        chunk_index=chunk.chunk_index,
        distance=chunk.distance,
        similarity=chunk.similarity,
    )
