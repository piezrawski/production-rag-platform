from uuid import UUID

from fastapi.testclient import TestClient

from app.db.models import Document
from app.db.session import SessionLocal
from app.main import app

client = TestClient(app)


def upload_sample_document() -> UUID:
    response = client.post(
        "/documents",
        files={
            "file": ("read-test.txt", b"This is a document for read endpoint tests.", "text/plain")
        },
    )

    assert response.status_code == 201

    return UUID(response.json()["id"])


def delete_document(document_id: UUID) -> None:
    db = SessionLocal()

    try:
        document = db.get(Document, document_id)
        if document is not None:
            db.delete(document)
            db.commit()
    finally:
        db.close()


def test_can_list_documents() -> None:
    document_id = upload_sample_document()

    try:
        response = client.get("/documents")

        assert response.status_code == 200

        data = response.json()

        assert isinstance(data, list)
        assert any(item["id"] == str(document_id) for item in data)
    finally:
        delete_document(document_id)


def test_can_get_document_detail() -> None:
    document_id = upload_sample_document()

    try:
        response = client.get(f"/documents/{document_id}")

        assert response.status_code == 200

        data = response.json()

        assert data["id"] == str(document_id)
        assert data["filename"] == "read-test.txt"
        assert data["status"] == "processed"
        assert data["chunk_count"] == 1
    finally:
        delete_document(document_id)


def test_can_list_document_chunks() -> None:
    document_id = upload_sample_document()

    try:
        response = client.get(f"/documents/{document_id}/chunks")

        assert response.status_code == 200

        data = response.json()

        assert len(data) == 1
        assert data[0]["document_id"] == str(document_id)
        assert data[0]["chunk_index"] == 0
        assert data[0]["content"] == "This is a document for read endpoint tests."
    finally:
        delete_document(document_id)


def test_returns_404_for_missing_document() -> None:
    missing_id = "00000000-0000-0000-0000-000000000000"

    response = client.get(f"/documents/{missing_id}")

    assert response.status_code == 404
