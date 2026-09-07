import pytest

from app.rag.chunking import DocumentPage, create_chunks


def test_create_chunks_keeps_page_section_and_overlap() -> None:
    pages = [
        DocumentPage(
            page_number=3,
            section="Assigning a Control Owner",
            text="one two three four five six seven eight nine",
        )
    ]

    chunks = create_chunks(pages, chunk_size=5, chunk_overlap=1)

    assert [chunk.content for chunk in chunks] == [
        "one two three four five",
        "five six seven eight nine",
    ]
    assert all(chunk.page_number == 3 for chunk in chunks)
    assert all(chunk.section == "Assigning a Control Owner" for chunk in chunks)


def test_create_chunks_does_not_mix_pages() -> None:
    pages = [
        DocumentPage(page_number=1, section="First", text="one two three"),
        DocumentPage(page_number=2, section="Second", text="four five six"),
    ]

    chunks = create_chunks(pages, chunk_size=5, chunk_overlap=1)

    assert [(chunk.page_number, chunk.content) for chunk in chunks] == [
        (1, "one two three"),
        (2, "four five six"),
    ]


def test_create_chunks_rejects_invalid_overlap() -> None:
    with pytest.raises(ValueError, match="chunk_overlap"):
        create_chunks([], chunk_size=5, chunk_overlap=5)
