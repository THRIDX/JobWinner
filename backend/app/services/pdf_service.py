from __future__ import annotations

from io import BytesIO

from pypdf import PdfReader


def extract_text_from_pdf_bytes(file_bytes: bytes) -> tuple[str, int]:
    if not file_bytes:
        raise ValueError("Uploaded PDF is empty.")
    reader = PdfReader(BytesIO(file_bytes))
    page_texts: list[str] = []
    for page in reader.pages:
        page_texts.append((page.extract_text() or "").strip())
    text = "\n\n".join([chunk for chunk in page_texts if chunk]).strip()
    return text, len(reader.pages)
