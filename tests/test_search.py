from uuid import UUID

from fastapi.testclient import TestClient

from app.db.models import Document
from app.db.session import SessionLocal
from app.main import app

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


def test_can_search_uploaded_document_chunks() -> None:
    content = b"Unique vector search test phrase for retrieval."

    upload_response = client.post(
        "/documents",
        files={"file": ("search-test.txt", content, "text/plain")},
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
        assert data[0]["document_filename"] == "search-test.txt"
        assert data[0]["chunk_index"] == 0
        assert data[0]["content"] == content.decode("utf-8")
        assert isinstance(data[0]["distance"], float)
    finally:
        delete_document(document_id)


def test_search_rejects_blank_query() -> None:
    response = client.post(
        "/search",
        json={
            "query": "   ",
            "top_k": 5,
        },
    )

    assert response.status_code == 400
