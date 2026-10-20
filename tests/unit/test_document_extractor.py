from io import BytesIO

import pytest
from docx import Document

from app.rag.document_extractor import document_file_type, extract_document_chunks_from_bytes


def test_docx_preserves_headings_tables_and_arabic_text() -> None:
    document = Document()
    document.add_heading("الضوابط", level=1)
    document.add_paragraph("إسناد مالك الضابط إلى مستخدم معتمد.")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "الدور"
    table.cell(0, 1).text = "مالك الضابط"
    content = BytesIO()
    document.save(content)

    chunks = extract_document_chunks_from_bytes(content.getvalue(), "controls.docx")

    assert len(chunks) == 1
    assert chunks[0].page_number == 1
    assert chunks[0].section == "الضوابط"
    assert "الدور | مالك الضابط" in chunks[0].content


def test_markdown_headings_keep_section_metadata() -> None:
    chunks = extract_document_chunks_from_bytes(
        "# Controls\nAssign an owner.\n## Review\nراجع الضابط.".encode(),
        "synthetic.md",
    )

    assert [chunk.section for chunk in chunks] == ["Controls", "Review"]
    assert all(chunk.page_number == 1 for chunk in chunks)


def test_utf8_text_is_one_page_with_filename_section() -> None:
    chunks = extract_document_chunks_from_bytes("كيفية إنشاء مورد؟".encode(), "supplier.txt")

    assert chunks[0].section == "supplier"
    assert chunks[0].page_number == 1
    assert "مورد" in chunks[0].content


def test_format_validation_and_empty_text() -> None:
    assert document_file_type("guide.markdown") == "md"
    with pytest.raises(ValueError, match="Upload a PDF"):
        document_file_type("guide.doc")
    with pytest.raises(ValueError, match="no extractable text"):
        extract_document_chunks_from_bytes(b"\n \n", "empty.txt")
    with pytest.raises(ValueError, match="binary data"):
        extract_document_chunks_from_bytes(b"hello\x00world", "binary.txt")
