"""Run the home loan simulation on the household's own mortgage, offset and recent spending."""

from datetime import date

from pydantic import Field

from app.billing.category_settings import read_settings
from app.billing.store import list_statements
from app.core.errors import InvalidInputError
from app.finance.accounts import Account, list_accounts
from app.finance.expenses import list_expenses
from app.finance.loan_simulation import LoanProjection, LoanTerms, project_loan
from app.finance.monthly_summary import summarize_months

SPENDING_MONTHS = 6


class HomeLoanSimulation(LoanProjection):
    loan_cents: int = Field(description="Total of the latest mortgage balances.")
    offset_cents: int = Field(description="Total of the latest offset account balances.")
    monthly_spending_cents: int = Field(description="Spending used in the simulation.")
    spending_months: int = Field(description="Months averaged for spending; 0 when it was entered by hand.")


def _total(accounts: list[Account], side: str, kind: str) -> int:
    return sum(account.balance_cents for account in accounts if account.side == side and account.kind == kind)


def recent_spending(customer_id: str, today: date) -> tuple[int, int]:
    """Average spending over the last complete months that have any, and how many months that was."""
    before = date(today.year, today.month, 1)
    end = date(before.year - (before.month == 1), (before.month - 2) % 12 + 1, 1).strftime("%Y-%m")
    summary = summarize_months(
        list_statements(customer_id), end=end, expenses=list_expenses(customer_id),
        valid_categories=read_settings(customer_id).categories, today=today,
    )
    totals: dict[str, int] = {}
    for month in summary.months:
        totals[month.month] = totals.get(month.month, 0) + month.spending_cents
    recent = [totals[month] for month in sorted(totals)[-SPENDING_MONTHS:]]
    return (round(sum(recent) / len(recent)), len(recent)) if recent else (0, 0)


def simulate_home_loan(customer_id: str | None, terms: LoanTerms, today: date | None = None) -> HomeLoanSimulation:
    today = today or date.today()
    accounts = list_accounts(customer_id) if customer_id else []
    loan = _total(accounts, "liability", "mortgage")
    if not loan:
        raise InvalidInputError("Add a mortgage with a balance on the Net worth page first.")
    offset = _total(accounts, "asset", "offset")
    if terms.monthly_spending_cents is None:
        spending, months = recent_spending(customer_id, today)
    else:
        spending, months = terms.monthly_spending_cents, 0
    projection = project_loan(loan, offset, terms, spending, today)
    return HomeLoanSimulation(**projection.model_dump(), loan_cents=loan, offset_cents=offset,
                              monthly_spending_cents=spending, spending_months=months)
