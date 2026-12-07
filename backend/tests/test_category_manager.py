import pytest
from fastapi.testclient import TestClient

from app.billing.category_settings import read_settings
from app.billing.schemas import AnalysisDraft, TransactionDraft, TransactionIdentity
from app.billing.store import save_statement
from app.core import database as db_module
from app.documents import service
from app.documents.schemas import DocumentResponse
from app.main import app


@pytest.fixture(autouse=True)
def isolated_library(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")


def _save(customer_id, identifier, description):
    document = DocumentResponse(
        id=identifier, filename=f"{identifier}.pdf", size_bytes=10, status="parsed",
        created_at="2026-11-02T00:00:00Z", document_type="credit_card_statement",
    )
    with db_module.database(write=True) as connection:
        connection.execute(
            "INSERT INTO documents (id, filename, size_bytes, status, created_at, document_type, customer_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (identifier, document.filename, 10, "parsed", document.created_at.isoformat(), document.document_type, customer_id),
        )
    draft = AnalysisDraft(
        summary={"kind": "credit_card_statement"}, summary_pages=[1],
        transactions=[TransactionDraft(
            kind="purchase", description=description, amount_cents=1250, category="shopping",
            page_number=1, excerpt=description, source_matched=True,
        )],
    )
    return document, save_statement(customer_id, document, draft)


def _rows(client):
    return {
        item["document_id"]: item["analysis"]["transactions"][0]
        for item in client.get("/api/bills/statements").json()
    }


def test_apply_moves_existing_and_future_matches_with_single_edit_override(new_customer):
    customer_id, cookies = new_customer()
    _, draft = _save(customer_id, "first", "SAMPLE  MERCHANT")
    _save(customer_id, "second", "sample merchant")
    _save(customer_id, "unmatched", "SAMPLE MERCHANT TWO")
    identity = TransactionIdentity.from_row(draft.transactions[0]).model_dump(mode="json")
    with TestClient(app, cookies=cookies) as client:
        path = "/api/bills/statements/first/transactions/0/category"
        assert client.patch(path, json={"category": "health", "transaction": identity}).status_code == 200
        defaults = client.get("/api/bills/categories").json()
        assert defaults["revision"] == 0 and "others" in defaults["categories"]
        categories = {**defaults["categories"], "clubs": "Local clubs"}
        changes = {"revision": 0, "categories": categories, "moves": {"Sample Merchant": "clubs"}}
        assert client.put("/api/bills/categories", json=changes).status_code == 200
        assert client.put("/api/bills/categories", json=changes).status_code == 409
        rows = _rows(client)
        assert rows["first"]["category"] == rows["second"]["category"] == "clubs"
        assert rows["unmatched"]["category"] == "shopping"
        assert rows["first"]["amount_cents"] == 1250
        _, future = _save(customer_id, "future", " SAMPLE merchant ")
        assert future.transactions[0].category == "clubs"
        assert client.patch(path, json={"category": "education", "transaction": identity}).status_code == 200
        assert _rows(client)["first"]["category"] == "education"
        assert _rows(client)["second"]["category"] == "clubs"
    assert read_settings(customer_id).categories["clubs"] == "Local clubs"


def test_rename_and_delete_keep_category_ids_and_fallback(new_customer):
    customer_id, cookies = new_customer()
    _save(customer_id, "one", "SAMPLE SHOP")
    with TestClient(app, cookies=cookies) as client:
        categories = client.get("/api/bills/categories").json()["categories"]
        categories["shopping"] = "Retail"
        assert client.put("/api/bills/categories", json={
            "revision": 0, "categories": categories,
        }).status_code == 200
        assert _rows(client)["one"]["category"] == "shopping"
        categories.pop("shopping")
        assert client.put("/api/bills/categories", json={
            "revision": 1, "categories": categories,
        }).status_code == 200
        assert _rows(client)["one"]["category"] == "others"
        categories.pop("others")
        assert client.put("/api/bills/categories", json={
            "revision": 2, "categories": categories,
        }).status_code == 422
