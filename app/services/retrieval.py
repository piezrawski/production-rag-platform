from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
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

    @property
    def similarity(self) -> float:
        return 1.0 - self.distance


def retrieve_chunks(
    query: str,
    db: Session,
    top_k: int = 5,
    max_distance: float | None = None,
) -> list[RetrievedChunk]:
    normalized_query = query.strip()

    if not normalized_query:
        return []

    embedding_provider = get_embedding_provider()
    query_embedding = embedding_provider.embed_text(normalized_query)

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
