import pytest
from fastapi.testclient import TestClient

from app.billing.schemas import AnalysisDraft, SavedStatement, TransactionDraft
from app.billing.store import save_statement
from app.core import database as db_module
from app.core.errors import InvalidInputError
from app.documents import service
from app.documents.schemas import DocumentResponse
from app.finance.monthly_summary import summarize_months
from app.main import app


def _row(date, description, cents, kind="purchase", category="groceries"):
    return TransactionDraft(
        date=date, description=description, amount_cents=cents, kind=kind,
        category=category if kind in {"purchase", "refund"} else None,
        excerpt=description, page_number=1, source_matched=True,
    )


def _statement(document_id, rows, currency="AUD"):
    analysis = AnalysisDraft(summary={"kind": "credit_card_statement", "currency": currency},
                             summary_pages=[1], transactions=rows)
    return SavedStatement(document_id=document_id, filename=f"{document_id}.pdf", analysis=analysis)


def test_groups_spending_fees_and_payments_by_month():
    statement = _statement("a", [
        _row("2026-10-30", "Corner Grocer", 4000),
        _row("2026-11-03", "Corner Grocer", 4520),
        _row("2026-11-04", "City Transit", 1250, category="transport"),
        _row("2026-11-05", "Corner Grocer refund", -520, kind="refund"),
        _row("2026-11-06", "Interest", 300, kind="interest"),
        _row("2026-11-15", "Payment received", -20000, kind="payment"),
        _row(None, "Undated purchase", 100),
    ])
    result = summarize_months([statement])
    assert [month.month for month in result.months] == ["2026-10", "2026-11"]
    november = result.months[1]
    assert november.spending_cents == 5250
    assert november.categories == {"groceries": 4000, "transport": 1250}
    assert november.card_categories == november.categories and november.manual_categories == {}
    assert november.fees_cents == 300 and november.payments_cents == 20000
    assert november.transaction_count == 5 and november.currency == "AUD"
    assert result.undated_transactions == 1


def test_counts_rows_repeated_across_statements_once():
    row = _row("2026-11-03", "Coffee", 500)
    first = _statement("a", [row, row])
    overlap = _statement("b", [row, _row("2026-11-04", "Bakery", 700)])
    result = summarize_months([first, overlap])
    assert result.months[0].spending_cents == 1700
    assert result.duplicate_transactions == 1


def test_filters_months_and_rejects_bad_ranges():
    statement = _statement("a", [_row("2026-09-01", "A", 100), _row("2026-11-01", "B", 200)])
    assert [m.month for m in summarize_months([statement], start="2026-10").months] == ["2026-11"]
    assert [m.month for m in summarize_months([statement], end="2026-10").months] == ["2026-09"]
    with pytest.raises(InvalidInputError):
        summarize_months([statement], start="2026-13")


def test_monthly_summary_endpoint_uses_saved_statements(tmp_path, monkeypatch, new_customer):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    customer_id, cookies = new_customer()
    document = DocumentResponse(id="doc-1", filename="nov.pdf", size_bytes=10, status="parsed",
                                created_at="2026-12-01T00:00:00Z", document_type="credit_card_statement")
    with db_module.database(write=True) as connection:
        connection.execute(
            "INSERT INTO documents (id, filename, size_bytes, status, created_at, document_type, customer_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (document.id, document.filename, 10, "parsed", document.created_at.isoformat(),
             document.document_type, customer_id),
        )
    save_statement(customer_id, document, _statement("doc-1", [_row("2026-11-03", "Grocer", 4520)]).analysis)
    with TestClient(app, cookies=cookies) as client:
        body = client.get("/api/finance/monthly-summary").json()
        assert body["months"][0]["month"] == "2026-11"
        assert body["months"][0]["categories"] == {"groceries": 4520}
        assert client.get("/api/finance/monthly-summary?start=bad").status_code == 422
    with TestClient(app) as anonymous:
        assert anonymous.get("/api/finance/monthly-summary").json()["months"] == []
