from pathlib import Path

import pytest

from app.rag.pdf_extractor import (
    extract_pdf_chunks,
    extract_pdf_chunks_from_bytes,
    extract_pdf_pages,
)

SAMPLE_DOCUMENTS = Path("sample_data/documents")
IMTITHAL_PDF = SAMPLE_DOCUMENTS / "imtithal/synthetic_imtithal_controls_guide_v1.0.pdf"
EMDAD_PDF = SAMPLE_DOCUMENTS / "emdad/synthetic_emdad_procurement_guide_v1.0.pdf"


def test_extract_imtithal_pages_keeps_page_and_section() -> None:
    pages = extract_pdf_pages(IMTITHAL_PDF)

    assert len(pages) == 3
    assert pages[1].page_number == 2
    assert pages[1].section == "Assigning a Control Owner"
    assert "INT-AI-01 / SYNTHETIC TEST DOCUMENT" not in pages[1].text


def test_extract_and_chunk_each_platform_separately() -> None:
    imtithal_chunks = extract_pdf_chunks(IMTITHAL_PDF)
    emdad_chunks = extract_pdf_chunks(EMDAD_PDF)

    imtithal_text = " ".join(chunk.content for chunk in imtithal_chunks)
    emdad_text = " ".join(chunk.content for chunk in emdad_chunks)

    assert "Assigning a Control Owner" in imtithal_text
    assert "Creating a New Supplier" not in imtithal_text
    assert "Creating a New Supplier" in emdad_text
    assert "Assigning a Control Owner" not in emdad_text
    assert {chunk.page_number for chunk in imtithal_chunks} == {1, 2, 3}
    assert {chunk.page_number for chunk in emdad_chunks} == {1, 2, 3}


def test_extract_pdf_pages_rejects_non_pdf_file(tmp_path: Path) -> None:
    text_file = tmp_path / "document.txt"
    text_file.write_text("synthetic text", encoding="utf-8")

    with pytest.raises(ValueError, match="Only PDF"):
        extract_pdf_pages(text_file)


def test_extract_uploaded_pdf_bytes() -> None:
    chunks = extract_pdf_chunks_from_bytes(
        IMTITHAL_PDF.read_bytes(),
        IMTITHAL_PDF.name,
    )

    assert {chunk.page_number for chunk in chunks} == {1, 2, 3}
    assert any(chunk.section == "Assigning a Control Owner" for chunk in chunks)
