import pytest
from fastapi.testclient import TestClient

from app.billing.schemas import AnalysisDraft, TransactionDraft, TransactionIdentity
from app.billing.store import save_statement
from app.core import database as db_module
from app.documents import service
from app.documents.schemas import DocumentResponse
from app.main import app


@pytest.fixture
def statement(tmp_path, monkeypatch, new_customer):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    customer_id, cookies = new_customer()
    document = DocumentResponse(
        id="test-statement", filename="test.pdf", size_bytes=10, status="parsed",
        created_at="2026-11-02T00:00:00Z", document_type="credit_card_statement",
    )
    with db_module.database(write=True) as connection:
        connection.execute(
            "INSERT INTO documents (id, filename, size_bytes, status, created_at, document_type, customer_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (document.id, document.filename, document.size_bytes, document.status,
             document.created_at.isoformat(), document.document_type, customer_id),
        )
    original = AnalysisDraft(
        summary={"kind": "credit_card_statement"}, summary_pages=[1],
        balance_difference_cents=0,
        transactions=[
            TransactionDraft(
                kind="purchase", amount_cents=1250, description="Sample school",
                date="2026-11-01", category="others", page_number=1,
                excerpt="Sample school 12.50", source_matched=True,
            ),
            TransactionDraft(
                kind="payment", amount_cents=-1250, description="Card repayment",
                page_number=1, excerpt="Card repayment", source_matched=True,
            ),
        ],
    )
    save_statement(customer_id, document, original)
    return document, original, customer_id, cookies


def _body(row, category="education"):
    return {"category": category, "transaction": TransactionIdentity.from_row(row).model_dump(mode="json")}


def test_category_edit_persists_and_survives_reanalysis(statement):
    document, original, customer_id, cookies = statement
    base = f"/api/bills/statements/{document.id}"
    with TestClient(app, cookies=cookies) as client:
        response = client.patch(f"{base}/transactions/0/category", json=_body(original.transactions[0]))
        assert response.status_code == 200
        row = response.json()["analysis"]["transactions"][0]
        assert row["category"] == "education" and row["category_overridden"] is True
        assert row["amount_cents"] == 1250
        assert response.json()["analysis"]["balance_difference_cents"] == 0
        assert client.get("/api/bills/statements").json() == [response.json()]

    save_statement(customer_id, document, original)
    with db_module.database(write=True) as db:
        row = db.execute(
            "SELECT category, category_overridden FROM credit_card_transactions WHERE document_id = ? AND row_index = 0",
            (document.id,),
        ).fetchone()
    assert tuple(row) == ("education", 1)


def test_category_edit_rejects_other_fields_bad_category_and_stale_rows(statement):
    document, original, customer_id, cookies = statement
    base = f"/api/bills/statements/{document.id}/transactions"
    with TestClient(app, cookies=cookies) as client:
        assert client.patch(f"{base}/0/category", json=_body(original.transactions[0], "invalid")).status_code == 422
        assert client.patch(f"{base}/1/category", json=_body(original.transactions[1])).status_code == 422
        body = _body(original.transactions[0])
        assert client.patch(f"{base}/0/category", json={**body, "amount_cents": 2000}).status_code == 422
        body["transaction"]["description"] = "Stale transaction"
        assert client.patch(f"{base}/0/category", json=body).status_code == 409
        actual = client.get("/api/bills/statements").json()[0]["analysis"]["transactions"][0]
        assert actual["category"] == "others"
        assert actual["amount_cents"] == 1250
