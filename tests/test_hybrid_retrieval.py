from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.db.models import Document
from app.db.session import SessionLocal
from app.main import app
from app.services.retrieval import RetrievedChunk, merge_chunks_with_rrf

client = TestClient(app)


def delete_document(document_id: UUID) -> None:
    db = SessionLocal()

    try:
        document = db.get(Document, document_id)
        if document is not None:
            db.delete(document)
            db.commit()
    finally:
        db.close()


def test_hybrid_search_returns_keyword_match() -> None:
    content = b"The warranty keyword is alphaomega."

    upload_response = client.post(
        "/documents",
        files={"file": ("hybrid-keyword-test.txt", content, "text/plain")},
    )

    assert upload_response.status_code == 201

    document_id = UUID(upload_response.json()["id"])

    try:
        search_response = client.post(
            "/search",
            json={
                "query": "alphaomega",
                "top_k": 1,
                "retrieval_mode": "hybrid",
            },
        )

        assert search_response.status_code == 200

        data = search_response.json()

        assert len(data) == 1
        assert data[0]["document_id"] == str(document_id)
        assert data[0]["document_filename"] == "hybrid-keyword-test.txt"
        assert data[0]["retrieval_score"] is not None
        assert data[0]["keyword_rank"] is not None
    finally:
        delete_document(document_id)


def test_vector_search_still_works_as_default() -> None:
    content = b"Default vector mode should still work."

    upload_response = client.post(
        "/documents",
        files={"file": ("vector-default-test.txt", content, "text/plain")},
    )

    assert upload_response.status_code == 201

    document_id = UUID(upload_response.json()["id"])

    try:
        search_response = client.post(
            "/search",
            json={
                "query": content.decode("utf-8"),
                "top_k": 1,
            },
        )

        assert search_response.status_code == 200

        data = search_response.json()

        assert len(data) == 1
        assert data[0]["document_id"] == str(document_id)
    finally:
        delete_document(document_id)


def make_chunk(filename: str, distance: float = 0.5) -> RetrievedChunk:
    return RetrievedChunk(
        document_id=uuid4(),
        document_filename=filename,
        chunk_id=uuid4(),
        chunk_index=0,
        content="Test content.",
        token_count=2,
        distance=distance,
    )


def test_rrf_merge_deduplicates_chunks() -> None:
    chunk = make_chunk("same.txt")

    results = merge_chunks_with_rrf(
        vector_chunks=[chunk],
        keyword_chunks=[chunk],
        top_k=5,
    )

    assert len(results) == 1
    assert results[0].chunk_id == chunk.chunk_id
    assert results[0].retrieval_score is not None
