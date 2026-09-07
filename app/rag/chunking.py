from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentPage:
    page_number: int
    section: str
    text: str


@dataclass(frozen=True)
class DocumentChunk:
    chunk_index: int
    page_number: int
    section: str
    content: str


def create_chunks(
    pages: list[DocumentPage],
    chunk_size: int = 700,
    chunk_overlap: int = 100,
) -> list[DocumentChunk]:
    """Split each page into word-based chunks while preserving citation metadata."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be between zero and chunk_size - 1.")

    chunks: list[DocumentChunk] = []
    chunk_index = 0

    for page in pages:
        words = page.text.split()
        start = 0

        while start < len(words):
            end = min(start + chunk_size, len(words))
            chunks.append(
                DocumentChunk(
                    chunk_index=chunk_index,
                    page_number=page.page_number,
                    section=page.section,
                    content=" ".join(words[start:end]),
                )
            )
            chunk_index += 1

            if end == len(words):
                break
            start = end - chunk_overlap

    return chunks
