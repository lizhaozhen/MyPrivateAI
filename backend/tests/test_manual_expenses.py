from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.core import database as db_module
from app.documents import service
from app.finance.expenses import ManualExpenseInput
from app.finance.monthly_summary import summarize_months
from app.main import app

CASH = {"name": "Haircut", "amount_cents": 3500, "category": "others", "frequency": "once", "start_date": "2026-11-20"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    with TestClient(app) as client:
        yield client


def test_first_expense_starts_a_guest_session_and_can_be_edited_and_deleted(client):
    assert client.get("/api/finance/expenses").json() == []
    created = client.post("/api/finance/expenses", json={
        "name": "Car insurance", "amount_cents": 120000, "category": "transport",
        "frequency": "yearly", "start_date": "2026-07-01",
    })
    assert created.status_code == 201
    body = created.json()
    assert body["monthly_equivalent_cents"] == 10000 and body["currency"] == "AUD"
    assert client.get("/api/finance/expenses").json()[0]["id"] == body["id"]
    changed = client.put(f"/api/finance/expenses/{body['id']}", json={**CASH, "amount_cents": 4000})
    assert changed.json()["amount_cents"] == 4000 and changed.json()["next_date"] is None
    assert client.delete(f"/api/finance/expenses/{body['id']}").status_code == 204
    assert client.delete(f"/api/finance/expenses/{body['id']}").status_code == 404
    assert client.get("/api/finance/expenses").json() == []


@pytest.mark.parametrize("change", [
    {"category": "not_a_category"},
    {"amount_cents": 0},
    {"frequency": "daily"},
    {"end_date": "2026-01-01"},
    {"frequency": "monthly", "end_date": "2026-01-01"},
])
def test_invalid_expenses_are_rejected(client, change):
    assert client.post("/api/finance/expenses", json={**CASH, **change}).status_code == 422


def test_other_customers_cannot_change_an_expense(client, new_customer):
    expense_id = client.post("/api/finance/expenses", json=CASH).json()["id"]
    _other, cookies = new_customer()
    with TestClient(app, cookies=cookies) as other:
        assert other.put(f"/api/finance/expenses/{expense_id}", json=CASH).status_code == 404
        assert other.delete(f"/api/finance/expenses/{expense_id}").status_code == 404
        assert other.get("/api/finance/expenses").json() == []


def test_summary_adds_each_due_date_up_to_today():
    rego = ManualExpenseInput(name="Rego", amount_cents=80000, category="transport",
                              frequency="half_yearly", start_date="2026-03-10")
    cash = ManualExpenseInput(**CASH)
    future = ManualExpenseInput(**{**CASH, "start_date": "2027-01-05"})
    result = summarize_months([], expenses=[rego, cash, future], valid_categories={"transport"},
                              today=date(2026, 12, 14))
    assert [(m.month, m.manual_spending_cents) for m in result.months] == [
        ("2026-03", 80000), ("2026-09", 80000), ("2026-11", 3500)]
    november = result.months[-1]
    assert november.categories == {"others": 3500} and november.spending_cents == 3500
    assert november.manual_categories == {"others": 3500} and november.card_categories == {}


def test_summary_endpoint_combines_card_and_manual_spending(client):
    client.post("/api/finance/expenses", json=CASH)
    month = client.get("/api/finance/monthly-summary?start=2026-11&end=2026-11").json()["months"][0]
    assert month["manual_spending_cents"] == 3500 and month["card_spending_cents"] == 0
    assert month["spending_cents"] == 3500
