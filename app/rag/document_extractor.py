import re
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.rag.chunking import DocumentChunk, DocumentPage, create_chunks
from app.rag.pdf_extractor import extract_pdf_chunks_from_bytes

FILE_TYPES = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".txt": "txt",
    ".md": "md",
    ".markdown": "md",
}
CONTENT_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
    "md": "text/markdown",
}
MARKDOWN_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")


def document_file_type(filename: str) -> str:
    file_type = FILE_TYPES.get(Path(filename).suffix.casefold())
    if file_type is None:
        raise ValueError("Upload a PDF, DOCX, TXT, or Markdown file.")
    return file_type


def _text_pages(content: bytes, filename: str, markdown: bool) -> list[DocumentPage]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("Text and Markdown files must use UTF-8 encoding.") from error
    if "\x00" in text:
        raise ValueError("The text file contains binary data.")

    section = Path(filename).stem
    lines: list[str] = []
    pages: list[DocumentPage] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        heading = MARKDOWN_HEADING.fullmatch(line) if markdown else None
        if heading:
            if lines:
                pages.append(DocumentPage(1, section, "\n".join(lines)))
            section = heading.group(1).strip()
            lines = [section]
        else:
            lines.append(line)
    if lines:
        pages.append(DocumentPage(1, section, "\n".join(lines)))
    if not pages:
        raise ValueError("The document contains no extractable text.")
    return pages


def _docx_pages(content: bytes, filename: str) -> list[DocumentPage]:
    try:
        document = Document(BytesIO(content))
    except (BadZipFile, PackageNotFoundError, ValueError) as error:
        raise ValueError("The DOCX file could not be read.") from error

    section = Path(filename).stem
    lines: list[str] = []
    pages: list[DocumentPage] = []
    for block in document.iter_inner_content():
        if isinstance(block, Paragraph):
            line = " ".join(block.text.split())
            if not line:
                continue
            if block.style is not None and block.style.name.startswith("Heading"):
                if lines:
                    pages.append(DocumentPage(1, section, "\n".join(lines)))
                section = line
                lines = [line]
            else:
                lines.append(line)
        elif isinstance(block, Table):
            for row in block.rows:
                line = " | ".join(" ".join(cell.text.split()) for cell in row.cells)
                if line.strip(" |"):
                    lines.append(line)
    if lines:
        pages.append(DocumentPage(1, section, "\n".join(lines)))
    if not pages:
        raise ValueError("The document contains no extractable text.")
    return pages


def extract_document_chunks_from_bytes(
    content: bytes,
    filename: str,
    chunk_size: int = 700,
    chunk_overlap: int = 100,
) -> list[DocumentChunk]:
    file_type = document_file_type(filename)
    if file_type == "pdf":
        return extract_pdf_chunks_from_bytes(content, filename, chunk_size, chunk_overlap)
    if file_type == "docx":
        pages = _docx_pages(content, filename)
    else:
        pages = _text_pages(content, filename, markdown=file_type == "md")
    return create_chunks(pages, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
