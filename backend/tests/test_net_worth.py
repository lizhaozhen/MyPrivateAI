from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.core import database as db_module
from app.documents import service
from app.finance.accounts import Account, BalanceInput
from app.finance.net_worth import summarize_net_worth
from app.main import app

OFFSET = {"name": "Offset", "side": "asset", "kind": "offset", "balance": {"as_of": "2026-10-15", "amount_cents": 5_000_000}}
LOAN = {"name": "Home loan", "side": "liability", "kind": "mortgage", "balance": {"as_of": "2026-11-01", "amount_cents": 60_000_000}}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    with TestClient(app) as client:
        yield client


def test_accounts_keep_a_balance_history_and_can_be_renamed_and_deleted(client):
    assert client.get("/api/finance/accounts").json() == []
    created = client.post("/api/finance/accounts", json=OFFSET)
    assert created.status_code == 201
    account_id = created.json()["id"]
    balances = f"/api/finance/accounts/{account_id}/balances"
    client.post(balances, json={"as_of": "2026-12-01", "amount_cents": 5_500_000})
    replaced = client.post(balances, json={"as_of": "2026-12-01", "amount_cents": 5_600_000}).json()
    assert replaced["balance_cents"] == 5_600_000 and replaced["as_of"] == "2026-12-01"
    assert [point["amount_cents"] for point in replaced["history"]] == [5_000_000, 5_600_000]
    renamed = client.put(f"/api/finance/accounts/{account_id}", json={"name": "Offset (joint)", "kind": "cash"})
    assert renamed.json()["name"] == "Offset (joint)" and renamed.json()["kind"] == "cash"
    assert client.delete(f"{balances}/2026-12-01").json()["balance_cents"] == 5_000_000
    assert client.delete(f"{balances}/2026-10-15").status_code == 409
    assert client.delete(f"{balances}/2026-01-01").status_code == 404
    assert client.delete(f"/api/finance/accounts/{account_id}").status_code == 204
    assert client.get("/api/finance/accounts").json() == []


@pytest.mark.parametrize("change", [
    {"kind": "mortgage"},
    {"side": "debt"},
    {"name": " "},
    {"balance": {"as_of": "2999-01-01", "amount_cents": 100}},
    {"balance": {"as_of": "2026-01-01", "amount_cents": -1}},
])
def test_invalid_accounts_are_rejected(client, change):
    assert client.post("/api/finance/accounts", json={**OFFSET, **change}).status_code == 422


def test_an_asset_cannot_become_a_liability_kind(client):
    account_id = client.post("/api/finance/accounts", json=OFFSET).json()["id"]
    assert client.put(f"/api/finance/accounts/{account_id}", json={"name": "Offset", "kind": "mortgage"}).status_code == 422


def test_other_customers_cannot_see_or_change_an_account(client, new_customer):
    account_id = client.post("/api/finance/accounts", json=OFFSET).json()["id"]
    _other, cookies = new_customer()
    with TestClient(app, cookies=cookies) as other:
        assert other.get("/api/finance/accounts").json() == []
        assert other.post(f"/api/finance/accounts/{account_id}/balances",
                          json={"as_of": "2026-12-01", "amount_cents": 1}).status_code == 404
        assert other.delete(f"/api/finance/accounts/{account_id}").status_code == 404


def test_net_worth_endpoint_totals_the_latest_balances(client):
    assert client.get("/api/finance/net-worth").json()["months"] == []
    client.post("/api/finance/accounts", json=OFFSET)
    client.post("/api/finance/accounts", json=LOAN)
    body = client.get("/api/finance/net-worth").json()
    assert body["assets_cents"] == 5_000_000 and body["liabilities_cents"] == 60_000_000
    assert body["net_worth_cents"] == -55_000_000


def account(side: str, *points: tuple[str, int]) -> Account:
    history = [BalanceInput(as_of=day, amount_cents=cents) for day, cents in points]
    return Account(id=side, name=side, side=side, kind="other", currency="AUD",
                   balance_cents=history[-1].amount_cents, as_of=history[-1].as_of, history=history)


def test_month_end_values_carry_the_latest_balance_forward():
    savings = account("asset", ("2026-09-20", 1000), ("2026-11-30", 3000))
    car_loan = account("liability", ("2026-10-05", 400))
    result = summarize_net_worth([savings, car_loan], today=date(2026, 12, 14))
    assert [(m.month, m.assets_cents, m.liabilities_cents, m.net_worth_cents) for m in result.months] == [
        ("2026-09", 1000, 0, 1000), ("2026-10", 1000, 400, 600),
        ("2026-11", 3000, 400, 2600), ("2026-12", 3000, 400, 2600)]
    assert result.net_worth_cents == 2600
