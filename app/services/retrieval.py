from dataclasses import dataclass, replace
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentChunk
from app.services.embeddings import get_embedding_provider


@dataclass(frozen=True)
class RetrievedChunk:
    document_id: UUID
    document_filename: str
    chunk_id: UUID
    chunk_index: int
    content: str
    token_count: int | None
    distance: float
    retrieval_score: float | None = None
    keyword_rank: float | None = None

    @property
    def similarity(self) -> float:
        return 1.0 - self.distance


def retrieve_chunks(
    query: str,
    db: Session,
    top_k: int = 5,
    max_distance: float | None = None,
    retrieval_mode: str = "vector",
) -> list[RetrievedChunk]:
    normalized_query = query.strip()

    if not normalized_query:
        return []

    if retrieval_mode == "vector":
        return retrieve_vector_chunks(
            query=normalized_query,
            db=db,
            top_k=top_k,
            max_distance=max_distance,
        )

    if retrieval_mode == "hybrid":
        return retrieve_hybrid_chunks(
            query=normalized_query,
            db=db,
            top_k=top_k,
            max_distance=max_distance,
        )

    raise ValueError(f"Unsupported retrieval mode: {retrieval_mode}")


def retrieve_vector_chunks(
    query: str,
    db: Session,
    top_k: int,
    max_distance: float | None,
) -> list[RetrievedChunk]:
    embedding_provider = get_embedding_provider()
    query_embedding = embedding_provider.embed_text(query)

    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    stmt = (
        select(DocumentChunk, Document, distance.label("distance"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(DocumentChunk.embedding.is_not(None))
    )

    if max_distance is not None:
        stmt = stmt.where(distance <= max_distance)

    stmt = stmt.order_by(distance).limit(top_k)

    rows = db.execute(stmt).all()

    return [
        RetrievedChunk(
            document_id=document.id,
            document_filename=document.filename,
            chunk_id=chunk.id,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            token_count=chunk.token_count,
            distance=float(result_distance),
        )
        for chunk, document, result_distance in rows
    ]


def retrieve_keyword_chunks(
    query: str,
    db: Session,
    top_k: int,
    max_distance: float | None,
) -> list[RetrievedChunk]:
    embedding_provider = get_embedding_provider()
    query_embedding = embedding_provider.embed_text(query)

    distance = DocumentChunk.embedding.cosine_distance(query_embedding)
    text_vector = func.to_tsvector("english", DocumentChunk.content)
    text_query = func.plainto_tsquery("english", query)
    keyword_rank = func.ts_rank_cd(text_vector, text_query)

    stmt = (
        select(
            DocumentChunk,
            Document,
            distance.label("distance"),
            keyword_rank.label("keyword_rank"),
        )
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(DocumentChunk.embedding.is_not(None))
        .where(text_vector.op("@@")(text_query))
    )

    if max_distance is not None:
        stmt = stmt.where(distance <= max_distance)

    stmt = stmt.order_by(keyword_rank.desc()).limit(top_k)

    rows = db.execute(stmt).all()

    return [
        RetrievedChunk(
            document_id=document.id,
            document_filename=document.filename,
            chunk_id=chunk.id,
            chunk_index=chunk.chunk_index,
            content=chunk.content,
            token_count=chunk.token_count,
            distance=float(result_distance),
            keyword_rank=float(result_keyword_rank),
        )
        for chunk, document, result_distance, result_keyword_rank in rows
    ]


def retrieve_hybrid_chunks(
    query: str,
    db: Session,
    top_k: int,
    max_distance: float | None,
) -> list[RetrievedChunk]:
    candidate_limit = max(top_k * 5, 20)

    vector_chunks = retrieve_vector_chunks(
        query=query,
        db=db,
        top_k=candidate_limit,
        max_distance=max_distance,
    )
    keyword_chunks = retrieve_keyword_chunks(
        query=query,
        db=db,
        top_k=candidate_limit,
        max_distance=max_distance,
    )

    return merge_chunks_with_rrf(
        vector_chunks=vector_chunks,
        keyword_chunks=keyword_chunks,
        top_k=top_k,
    )


def merge_chunks_with_rrf(
    vector_chunks: list[RetrievedChunk],
    keyword_chunks: list[RetrievedChunk],
    top_k: int,
    rrf_k: int = 60,
) -> list[RetrievedChunk]:
    chunks_by_id: dict[UUID, RetrievedChunk] = {}
    scores_by_id: dict[UUID, float] = {}

    for rank, chunk in enumerate(vector_chunks, start=1):
        chunks_by_id[chunk.chunk_id] = chunk
        scores_by_id[chunk.chunk_id] = scores_by_id.get(chunk.chunk_id, 0.0) + (
            1.0 / (rrf_k + rank)
        )

    for rank, chunk in enumerate(keyword_chunks, start=1):
        chunks_by_id[chunk.chunk_id] = chunk
        scores_by_id[chunk.chunk_id] = scores_by_id.get(chunk.chunk_id, 0.0) + (
            1.0 / (rrf_k + rank)
        )

    merged_chunks = [
        replace(chunk, retrieval_score=scores_by_id[chunk_id])
        for chunk_id, chunk in chunks_by_id.items()
    ]

    return sorted(
        merged_chunks,
        key=lambda chunk: chunk.retrieval_score or 0.0,
        reverse=True,
    )[:top_k]
