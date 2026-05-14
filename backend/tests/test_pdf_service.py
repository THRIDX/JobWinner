import pytest

from app.services.pdf_service import extract_text_from_pdf_bytes


def test_extract_text_from_pdf_bytes_empty() -> None:
    with pytest.raises(ValueError):
        extract_text_from_pdf_bytes(b"")
