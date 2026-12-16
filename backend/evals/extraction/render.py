"""Draw a case as a text PDF with reportlab, so PyMuPDF reads it like a bank statement."""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from evals.extraction.cases import Case
from evals.extraction.formats import AMOUNT_X, Line, header, noise, row_lines, signed

TOP, BOTTOM, STEP = 800, 60, 15
ROWS_PER_PAGE = 16


class Writer:
    def __init__(self, path: Path) -> None:
        self.canvas = Canvas(str(path), pagesize=A4, invariant=1)
        self.canvas.setFont("Helvetica", 9)
        self.page, self.y = 1, TOP

    def line(self, segments: Line) -> None:
        if self.y < BOTTOM:
            self.new_page()
        for x, text in segments:
            self.canvas.drawString(x, self.y, text)
        self.y -= STEP

    def new_page(self) -> None:
        self.canvas.drawString(40, 30, f"Page {self.page}")
        self.canvas.showPage()
        self.canvas.setFont("Helvetica", 9)
        self.page, self.y = self.page + 1, TOP

    def save(self) -> None:
        self.canvas.drawString(40, 30, f"Page {self.page}")
        self.canvas.save()


def _multi_page(writer: Writer, case: Case) -> None:
    running = case.opening_cents
    for index, row in enumerate(case.transactions):
        if index and index % ROWS_PER_PAGE == 0:
            writer.line([(40, "Subtotal carried forward"), (AMOUNT_X, signed(running))])
            writer.new_page()
            writer.line([(40, f"{case.spec.issuer} Credit Card Statement (continued)")])
            writer.line([(40, "Balance brought forward"), (AMOUNT_X, signed(running))])
        for segments in row_lines("multi_page", row, index):
            writer.line(segments)
        running += row.amount_cents


def render_case(case: Case, path: Path) -> None:
    writer = Writer(path)
    for segments in header(case):
        writer.line(segments)
    if case.spec.layout == "multi_page":
        _multi_page(writer, case)
    else:
        middle = len(case.transactions) // 2
        for index, row in enumerate(case.transactions):
            if case.spec.layout == "noisy" and index == middle:
                for segments in noise(case):
                    writer.line(segments)
            for segments in row_lines(case.spec.layout, row, index):
                writer.line(segments)
    writer.line([])
    writer.line([(40, "Closing balance"), (AMOUNT_X, signed(case.closing_cents))])
    writer.save()
