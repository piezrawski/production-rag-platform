from io import BytesIO
from uuid import UUID

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app.core.embeddings import EMBEDDING_DIMENSIONS
from app.db.models import Document
from app.db.session import SessionLocal
from app.main import app

client = TestClient(app)


def create_pdf_bytes(text: str) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 720, text)
    pdf.save()
    return buffer.getvalue()


def test_can_upload_txt_document() -> None:
    response = client.post(
        "/documents",
        files={"file": ("sample.txt", b"This is a test document.", "text/plain")},
    )

    assert response.status_code == 201

    data = response.json()
    document_id = UUID(data["id"])

    assert data["filename"] == "sample.txt"
    assert data["content_type"] == "text/plain"
    assert data["file_size_bytes"] == len(b"This is a test document.")
    assert len(data["content_sha256"]) == 64
    assert data["status"] == "processed"
    assert data["chunk_count"] == 1

    db = SessionLocal()
    try:
        document = db.get(Document, document_id)
        assert document is not None
        assert document.filename == "sample.txt"
        assert document.chunks[0].embedding is not None
        assert len(document.chunks[0].embedding) == EMBEDDING_DIMENSIONS
        assert document.chunks[0].chunk_metadata["embedding_dimensions"] == EMBEDDING_DIMENSIONS
        assert "embedding_provider" in document.chunks[0].chunk_metadata
        assert "embedding_model" in document.chunks[0].chunk_metadata
        db.delete(document)
        db.commit()
    finally:
        db.close()


def test_rejects_non_txt_file() -> None:
    response = client.post(
        "/documents",
        files={"file": ("sample.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )

    assert response.status_code == 400


def test_can_upload_pdf_document() -> None:
    pdf_bytes = create_pdf_bytes("This PDF contains a refund policy.")

    response = client.post(
        "/documents",
        files={"file": ("policy.pdf", pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 201

    data = response.json()
    document_id = UUID(data["id"])

    db = SessionLocal()

    try:
        document = db.get(Document, document_id)

        assert document is not None
        assert document.filename == "policy.pdf"
        assert document.content_type == "application/pdf"
        assert len(document.chunks) == 1
        assert "This PDF contains a refund policy." in document.chunks[0].content
        assert document.chunks[0].chunk_metadata["extraction_method"] == "pypdf"

        db.delete(document)
        db.commit()
    finally:
        db.close()
