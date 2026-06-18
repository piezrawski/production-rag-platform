from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class TextExtractionError(Exception):
    pass


@dataclass(frozen=True)
class ExtractedText:
    text: str
    extraction_method: str


def extract_text_from_upload(
    filename: str,
    content_type: str,
    content: bytes,
) -> ExtractedText:
    extension = Path(filename).suffix.lower()

    if extension == ".txt" and content_type == "text/plain":
        return extract_text_from_txt(content)

    if extension == ".pdf" and content_type == "application/pdf":
        return extract_text_from_pdf(content)

    raise TextExtractionError("Unsupported file type.")


def extract_text_from_txt(content: bytes) -> ExtractedText:
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TextExtractionError("File must be valid UTF-8 text.") from exc

    return ExtractedText(
        text=text,
        extraction_method="utf8_text",
    )


def extract_text_from_pdf(content: bytes) -> ExtractedText:
    try:
        reader = PdfReader(BytesIO(content))
    except PdfReadError as exc:
        raise TextExtractionError("PDF could not be read.") from exc

    if reader.is_encrypted:
        raise TextExtractionError("Encrypted PDFs are not supported.")

    page_texts: list[str] = []

    for page in reader.pages:
        text = page.extract_text() or ""
        text = text.strip()

        if text:
            page_texts.append(text)

    extracted_text = "\n\n".join(page_texts).strip()

    if not extracted_text:
        raise TextExtractionError(
            "PDF does not contain extractable text. OCR is not supported yet."
        )

    return ExtractedText(
        text=extracted_text,
        extraction_method="pypdf",
    )
