import re
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.rag.chunking import DocumentChunk, DocumentPage, create_chunks

REPEATED_HEADER_LINES = {
    "INT-AI-01 / SYNTHETIC TEST DOCUMENT",
    "Not official APTWatch product documentation",
}
PAGE_LABEL = re.compile(r"^Page\s+\d+$", re.IGNORECASE)


def _clean_page_text(raw_text: str) -> list[str]:
    lines: list[str] = []

    for raw_line in raw_text.splitlines():
        line = " ".join(raw_line.split())
        if not line or line in REPEATED_HEADER_LINES or PAGE_LABEL.fullmatch(line):
            continue
        lines.append(line)

    return lines


def extract_pdf_pages(pdf_path: Path) -> list[DocumentPage]:
    """Extract readable pages and citation metadata from one approved PDF."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF file does not exist: {pdf_path}")
    if pdf_path.suffix.casefold() != ".pdf":
        raise ValueError("Only PDF files are supported in this phase.")

    try:
        reader = PdfReader(pdf_path)
    except (OSError, PdfReadError) as error:
        raise ValueError(f"The PDF could not be read: {pdf_path.name}") from error

    return _extract_reader_pages(reader, pdf_path.name)


def extract_pdf_pages_from_bytes(
    pdf_content: bytes,
    filename: str,
) -> list[DocumentPage]:
    """Extract pages from a PDF received through the administration interface."""
    try:
        reader = PdfReader(BytesIO(pdf_content))
    except (OSError, PdfReadError) as error:
        raise ValueError(f"The PDF could not be read: {filename}") from error

    return _extract_reader_pages(reader, filename)


def _extract_reader_pages(reader: PdfReader, filename: str) -> list[DocumentPage]:
    pages: list[DocumentPage] = []
    for page_number, pdf_page in enumerate(reader.pages, start=1):
        lines = _clean_page_text(pdf_page.extract_text() or "")
        if not lines:
            continue

        pages.append(
            DocumentPage(
                page_number=page_number,
                section=lines[0],
                text="\n".join(lines),
            )
        )

    if not pages:
        raise ValueError(f"The PDF contains no extractable text: {filename}")

    return pages


def extract_pdf_chunks(
    pdf_path: Path,
    chunk_size: int = 700,
    chunk_overlap: int = 100,
) -> list[DocumentChunk]:
    """Extract one PDF and split its pages into citation-aware chunks."""
    pages = extract_pdf_pages(pdf_path)
    return create_chunks(pages, chunk_size=chunk_size, chunk_overlap=chunk_overlap)


def extract_pdf_chunks_from_bytes(
    pdf_content: bytes,
    filename: str,
    chunk_size: int = 700,
    chunk_overlap: int = 100,
) -> list[DocumentChunk]:
    """Split an uploaded PDF into citation-aware chunks without saving the file."""
    pages = extract_pdf_pages_from_bytes(pdf_content, filename)
    return create_chunks(pages, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
