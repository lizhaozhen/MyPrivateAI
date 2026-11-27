from dataclasses import dataclass
from typing import List

from app.ingestion.parser import ParsedPage


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    page_number: int
    start_offset: int
    end_offset: int
    text: str


def _find_chunk_end(text: str, start: int, size: int) -> int:
    end = min(start + size, len(text))
    if end < len(text):
        lower_bound = start + int(size * 0.65)
        boundary = max(text.rfind(" ", lower_bound, end), text.rfind("\n", lower_bound, end))
        if boundary <= start:
            boundary = max(text.rfind(" ", start, end), text.rfind("\n", start, end))
        if boundary > start:
            end = boundary
    return end


def _next_chunk_start(text: str, current: int, end: int, overlap: int) -> int:
    candidate = max(end - overlap, current + 1)
    while candidate < end and not text[candidate - 1].isspace():
        candidate += 1
    return candidate


def chunk_pages(
    pages: List[ParsedPage], chunk_size: int = 900, overlap: int = 120
) -> List[TextChunk]:
    """Split page text into overlapping chunks without crossing page boundaries."""
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Chunk size must be positive and larger than the overlap.")
    chunks = []
    for page in pages:
        text = page.text.strip()
        start = 0
        while start < len(text):
            end = _find_chunk_end(text, start, chunk_size)
            content = text[start:end].strip()
            if content:
                chunks.append(TextChunk(len(chunks), page.page_number, start, end, content))
            if end >= len(text):
                break
            start = _next_chunk_start(text, start, end, overlap)
    return chunks
