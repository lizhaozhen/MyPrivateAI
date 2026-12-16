"""Rebuild a page as text rows that keep column positions.

PyMuPDF's plain text puts each fragment on its own line, so an amount under a Credit
heading arrives with nothing to say which column it was in. Here words on the same row
are joined and padded to their horizontal position, so amounts stay under their headings.
"""

from statistics import median

import pymupdf

Word = tuple[float, float, float, float, str]


def _rows(words: list[Word]) -> list[list[Word]]:
    """Group words whose vertical centres are within half a line of each other."""
    rows: list[list[Word]] = []
    centre = None
    for word in sorted(words, key=lambda item: ((item[1] + item[3]) / 2, item[0])):
        middle, height = (word[1] + word[3]) / 2, word[3] - word[1]
        if rows and centre is not None and abs(middle - centre) <= height / 2:
            rows[-1].append(word)
        else:
            rows.append([word])
            centre = middle
    return [sorted(row, key=lambda item: item[0]) for row in rows]


def _character_width(words: list[Word]) -> float:
    widths = [(word[2] - word[0]) / len(word[4]) for word in words if word[4]]
    return max(median(widths), 1.0) if widths else 5.0


def layout_text(page: pymupdf.Page) -> str:
    words: list[Word] = [tuple(item[:5]) for item in page.get_text("words")]
    if not words:
        return ""
    width = _character_width(words)
    left = min(word[0] for word in words)
    lines = []
    for row in _rows(words):
        line = ""
        for x0, _, _, _, text in row:
            column = round((x0 - left) / width)
            line += " " * max(column - len(line), 1 if line else 0) + text
        lines.append(line.rstrip())
    return "\n".join(lines)
