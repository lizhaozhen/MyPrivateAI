from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.core import database as db_module
from app.documents import service
from app.finance.loan_simulation import MAX_MONTHS, LoanTerms, project_loan
from app.main import app

START = date(2026, 12, 18)
SIMULATION = "/api/finance/home-loan/simulation"


def _terms(rate=12.0, repayment=60_000, income=60_000, spending=None):
    return LoanTerms(annual_rate_percent=rate, monthly_repayment_cents=repayment, monthly_income_cents=income,
                     monthly_spending_cents=spending)


def test_charges_monthly_interest_and_moves_leftover_income_into_the_offset():
    result = project_loan(100_000, 0, _terms(), 0, START)
    assert [(p.month, p.loan_cents, p.offset_cents) for p in result.points] == [
        ("2026-12", 100_000, 0), ("2027-01", 41_000, 0), ("2027-02", 0, 18_590)]
    assert result.total_interest_cents == 1_410 == result.interest_without_offset_cents
    assert result.paid_off_month == "2027-02" and result.covered_month == "2027-02"
    assert result.offset_empty_month is None


def test_an_offset_saves_interest_and_covers_the_loan_before_payoff():
    terms = _terms(rate=6.0, repayment=400_000, income=900_000)
    result = project_loan(60_000_000, 5_000_000, terms, 300_000, START)
    assert result.total_interest_cents < result.interest_without_offset_cents
    assert result.covered_month < result.paid_off_month
    covered = next(p for p in result.points if p.month == result.covered_month)
    assert covered.offset_cents >= covered.loan_cents


def test_reports_when_spending_and_repayments_empty_the_offset():
    result = project_loan(100_000, 50_000, _terms(income=10_000), 20_000, START)
    assert result.offset_empty_month == "2027-01"
    assert all(point.offset_cents >= 0 for point in result.points)


def test_a_repayment_below_the_interest_never_pays_the_loan_off():
    result = project_loan(10_000_000, 0, _terms(repayment=50_000, income=50_000), 0, START)
    assert result.paid_off_month is None and result.covered_month is None
    assert len(result.points) == MAX_MONTHS + 1 and result.points[-1].loan_cents > 10_000_000


def test_rejects_rates_and_repayments_out_of_range():
    for change in ({"annual_rate_percent": 0}, {"annual_rate_percent": 31}, {"monthly_repayment_cents": 0}):
        with pytest.raises(ValueError):
            LoanTerms(**{"annual_rate_percent": 6, "monthly_repayment_cents": 1, "monthly_income_cents": 0, **change})


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    with TestClient(app) as client:
        yield client


def _account(client, side, kind, cents):
    client.post("/api/finance/accounts", json={
        "name": kind, "side": side, "kind": kind, "balance": {"as_of": "2026-11-01", "amount_cents": cents}})


def test_api_uses_the_accounts_and_average_recent_spending(client):
    body = {"annual_rate_percent": 6.1, "monthly_repayment_cents": 400_000, "monthly_income_cents": 900_000}
    assert client.post(SIMULATION, json=body).status_code == 422
    client.post("/api/finance/expenses", json={"name": "Rent", "amount_cents": 200_000, "category": "others",
                                               "frequency": "monthly", "start_date": "2025-01-01"})
    _account(client, "liability", "mortgage", 60_000_000)
    _account(client, "asset", "offset", 5_000_000)
    result = client.post(SIMULATION, json=body).json()
    assert result["loan_cents"] == 60_000_000 and result["offset_cents"] == 5_000_000
    assert result["monthly_spending_cents"] == 200_000 and result["spending_months"] == 6
    assert result["points"][0]["loan_cents"] == 60_000_000 and result["paid_off_month"]
    manual = client.post(SIMULATION, json={**body, "monthly_spending_cents": 0}).json()
    assert manual["spending_months"] == 0 and manual["paid_off_month"] <= result["paid_off_month"]
