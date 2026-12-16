import json

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from app.billing import extraction
from app.ingestion.parser import ParsedPage, extract_pages


def _two_column_pdf(path) -> None:
    canvas = Canvas(str(path), pagesize=A4)
    canvas.setFont("Helvetica", 9)
    for y, cells in ((700, ["Date", "Details", "Debit", "Credit"]),
                     (685, ["01/08/2026", "Corner Cafe", "12.50", ""]),
                     (670, ["02/08/2026", "Shoe Shop refund", "", "40.00"])):
        for x, text in zip((40, 110, 430, 500), cells, strict=True):
            canvas.drawString(x, y, text)
    canvas.save()


def test_layout_keeps_each_row_on_one_line_with_amounts_under_their_heading(tmp_path):
    _two_column_pdf(tmp_path / "statement.pdf")
    [page] = extract_pages(tmp_path / "statement.pdf")
    heading, purchase, refund = page.layout.splitlines()
    assert purchase.startswith("01/08/2026") and refund.startswith("02/08/2026")
    assert purchase.index("12.50") == heading.index("Debit")
    assert refund.index("40.00") == heading.index("Credit")
    assert "Credit\n" in page.text


def test_statement_analysis_reads_the_column_layout(monkeypatch):
    prompts = []
    replies = iter([json.dumps({"kind": "credit_card_statement"}), json.dumps({"transactions": [{
        "date": "2026-08-02", "description": "Shoe Shop refund", "amount_cents": -4000,
        "kind": "refund", "excerpt": "02/08/2026 Shoe Shop refund 40.00",
    }]})])

    def generate(prompt):
        prompts.append(prompt)
        return next(replies)

    monkeypatch.setattr(extraction, "generate_json", generate)
    page = ParsedPage(1, "02/08/2026\nShoe Shop refund\n40.00", "02/08/2026  Shoe Shop refund      40.00")
    draft = extraction.analyze_pages([page])
    assert all("Shoe Shop refund      40.00" in prompt for prompt in prompts)
    assert "under a Credit heading is negative" in prompts[1]
    assert draft.transactions[0].source_matched
