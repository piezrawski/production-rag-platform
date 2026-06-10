from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.api.routes import answers as answers_route
from app.db.models import Document
from app.db.session import SessionLocal
from app.main import app
from app.services.generation import FakeGenerationProvider

client = TestClient(app)


@pytest.fixture(autouse=True)
def use_fake_generation_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        answers_route,
        "get_generation_provider",
        lambda: FakeGenerationProvider(),
    )


def delete_document(document_id: UUID) -> None:
    db = SessionLocal()

    try:
        document = db.get(Document, document_id)
        if document is not None:
            db.delete(document)
            db.commit()
    finally:
        db.close()


def test_can_answer_question_with_retrieved_context() -> None:
    content = b"Customers can return unused products within 30 days."

    upload_response = client.post(
        "/documents",
        files={"file": ("answer-test.txt", content, "text/plain")},
    )

    assert upload_response.status_code == 201

    document_id = UUID(upload_response.json()["id"])

    try:
        answer_response = client.post(
            "/answers",
            json={
                "question": content.decode("utf-8"),
                "top_k": 5,
                "max_distance": 1.0,
            },
        )

        assert answer_response.status_code == 200

        data = answer_response.json()

        # import ipdb;
        # #code
        # ipdb.set_trace()

        assert data["answer"] is not None
        assert "Customers can return unused products within 30 days." in data["answer"]
        assert data["used_chunks"] >= 1
        assert data["fallback_reason"] is None
        assert data["confidence"] == 1.0
        assert data["reasoning_summary"]
        assert len(data["citations"]) == data["used_chunks"]
        assert isinstance(data["citations"][0]["distance"], float)
        assert isinstance(data["citations"][0]["similarity"], float)
        assert any(
            citation["document_id"] == str(document_id)
            and citation["document_filename"] == "answer-test.txt"
            and citation["chunk_index"] == 0
            for citation in data["citations"]
        )
    finally:
        delete_document(document_id)


def test_answer_returns_fallback_when_no_relevant_context() -> None:
    content = b"Customers can return unused products within 30 days."

    upload_response = client.post(
        "/documents",
        files={"file": ("fallback-test.txt", content, "text/plain")},
    )

    assert upload_response.status_code == 201

    document_id = UUID(upload_response.json()["id"])

    try:
        answer_response = client.post(
            "/answers",
            json={
                "question": "Completely unrelated question",
                "top_k": 5,
                "max_distance": 0.0,
            },
        )

        assert answer_response.status_code == 200

        data = answer_response.json()

        assert data["answer"] is None
        assert data["citations"] == []
        assert data["retrieved_chunks"] == 0
        assert data["used_chunks"] == 0
        assert data["fallback_reason"] == "No sufficiently relevant context was found."
        assert data["confidence"] is None
        assert data["reasoning_summary"] is None
    finally:
        delete_document(document_id)


def test_answer_rejects_blank_question() -> None:
    response = client.post(
        "/answers",
        json={
            "question": "   ",
            "top_k": 5,
        },
    )

    assert response.status_code == 400
