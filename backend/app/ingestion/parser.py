from dataclasses import dataclass
from pathlib import Path
from typing import List

import pymupdf


@dataclass(frozen=True)
class ParsedPage:
    page_number: int
    text: str


def extract_pages(pdf_path: Path) -> List[ParsedPage]:
    """Extract local PDF text while retaining one-based page numbers."""
    try:
        document = pymupdf.open(str(pdf_path))
    except Exception as error:
        raise ValueError("Unable to read this PDF file.") from error
    with document:
        if document.is_encrypted and not document.authenticate(""):
            raise ValueError("This PDF is password-protected.")
        pages = [
            ParsedPage(number, page.get_text("text").strip())
            for number, page in enumerate(document, start=1)
        ]
    if not any(page.text for page in pages):
        raise ValueError("No selectable text found. Scanned PDF OCR is not supported yet.")
    return pages
