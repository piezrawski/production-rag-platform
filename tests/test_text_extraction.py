from io import BytesIO

import pytest
from reportlab.pdfgen import canvas

from app.services.text_extraction import (
    TextExtractionError,
    extract_text_from_pdf,
    extract_text_from_txt,
)


def create_pdf_bytes(text: str) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 720, text)
    pdf.save()
    return buffer.getvalue()


def test_extract_text_from_txt() -> None:
    extracted = extract_text_from_txt(b"Hello from text file.")

    assert extracted.text == "Hello from text file."
    assert extracted.extraction_method == "utf8_text"


def test_extract_text_from_txt_rejects_invalid_utf8() -> None:
    with pytest.raises(TextExtractionError):
        extract_text_from_txt(b"\xff\xfe\x00")


def test_extract_text_from_pdf() -> None:
    pdf_bytes = create_pdf_bytes("Hello from PDF file.")

    extracted = extract_text_from_pdf(pdf_bytes)

    assert "Hello from PDF file." in extracted.text
    assert extracted.extraction_method == "pypdf"


def test_extract_text_from_pdf_rejects_invalid_pdf() -> None:
    with pytest.raises(TextExtractionError):
        extract_text_from_pdf(b"not a real pdf")
