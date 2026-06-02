from app.db.models import Document, DocumentChunk
from app.db.session import SessionLocal


def test_can_create_document_with_chunk() -> None:
    db = SessionLocal()

    try:
        document = Document(
            filename="sample.txt",
            content_type="text/plain",
            file_size_bytes=123,
            content_sha256="a" * 64,
            source_type="upload",
            status="processed",
        )
        document.chunks.append(
            DocumentChunk(
                chunk_index=0,
                content="This is a sample document chunk.",
                token_count=11,
                chunk_metadata={"section": "intro"},
            )
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        assert document.id is not None
        assert len(document.chunks) == 1
        assert document.chunks[0].content == "This is a sample document chunk."
        assert document.chunks[0].chunk_metadata["section"] == "intro"

        db.delete(document)
        db.commit()
    finally:
        db.close()
