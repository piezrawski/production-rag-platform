from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from app.db.models import Document
from app.db.session import SessionLocal
from app.main import app

client = TestClient(app)


def upload_sample_document() -> UUID:
    response = client.post(
        "/documents",
        files={"file": ("delete-test.txt", b"This is a test document for delete.", "text/plain")},
    )
    assert response.status_code == 201
    return UUID(response.json()["id"])


def test_can_delete_document() -> None:
    document_id = upload_sample_document()

    response = client.delete(f"/documents/{document_id}")
    assert response.status_code == 204

    db = SessionLocal()
    try:
        document = db.get(Document, document_id)
        assert document is None
    finally:
        db.close()


def test_delete_returns_404_for_missing_document() -> None:
    missing_id = str(uuid4())
    response = client.delete(f"/documents/{missing_id}")
    assert response.status_code == 404


def test_after_delete_get_returns_404() -> None:
    document_id = upload_sample_document()

    delete_response = client.delete(f"/documents/{document_id}")
    assert delete_response.status_code == 204

    get_response = client.get(f"/documents/{document_id}")
    assert get_response.status_code == 404
