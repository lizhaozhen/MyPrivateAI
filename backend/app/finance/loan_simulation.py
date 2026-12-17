"""Project a home loan and its offset account month by month until the loan is paid off."""

from dataclasses import dataclass
from datetime import date

from pydantic import BaseModel, Field

MAX_MONTHS = 50 * 12


class LoanTerms(BaseModel):
    """What the household enters: the loan's rate and repayment, and money in and out each month."""

    annual_rate_percent: float = Field(gt=0, le=30, description="Yearly interest rate, for example 6.1.")
    monthly_repayment_cents: int = Field(gt=0, le=100_000_000, description="Loan repayment each month.")
    monthly_income_cents: int = Field(ge=0, le=1_000_000_000, description="Take-home pay paid into the offset.")
    monthly_spending_cents: int | None = Field(
        default=None, ge=0, le=1_000_000_000,
        description="Spending paid from the offset. Leave out to use the average of recent months.")


class ProjectionPoint(BaseModel):
    month: str = Field(description="YYYY-MM; the balances at the end of this month.")
    loan_cents: int
    offset_cents: int


class LoanProjection(BaseModel):
    points: list[ProjectionPoint] = Field(description="Starting balances, then each month until payoff.")
    covered_month: str | None = Field(description="First month the offset is at least the loan balance.")
    paid_off_month: str | None = Field(description="Month the last repayment clears the loan; none within 50 years.")
    offset_empty_month: str | None = Field(description="First month spending and repayments empty the offset.")
    total_interest_cents: int = Field(description="Interest charged until payoff, with the offset.")
    interest_without_offset_cents: int = Field(description="Interest with the same repayments and no offset.")


@dataclass
class _Month:
    loan: int
    offset: int
    interest: int
    short: bool = False


def _next_month(month: date) -> date:
    return date(month.year + month.month // 12, month.month % 12 + 1, 1)


def _step(loan: int, offset: int, rate: float, repayment: int, surplus: int) -> _Month:
    """Charge interest on what the offset does not cover, repay, then add income less spending to the offset."""
    interest = round(max(0, loan - offset) * rate / 100 / 12)
    paid = min(repayment, loan + interest)
    left = offset + surplus - paid
    return _Month(loan=loan + interest - paid, offset=max(0, left), interest=interest, short=left < 0)


def _interest_without_offset(loan: int, rate: float, repayment: int) -> int:
    total = 0
    for _ in range(MAX_MONTHS):
        if loan <= 0:
            break
        month = _step(loan, 0, rate, repayment, 0)
        loan, total = month.loan, total + month.interest
    return total


def project_loan(loan_cents: int, offset_cents: int, terms: LoanTerms, spending_cents: int,
                 start: date) -> LoanProjection:
    """Simulate from the month of ``start``; interest is charged monthly at a twelfth of the yearly rate."""
    month, loan, offset = date(start.year, start.month, 1), loan_cents, offset_cents
    points = [ProjectionPoint(month=month.strftime("%Y-%m"), loan_cents=loan, offset_cents=offset)]
    covered = points[0].month if offset >= loan else None
    empty, total = None, 0
    surplus = terms.monthly_income_cents - spending_cents
    for _ in range(MAX_MONTHS):
        if loan <= 0:
            break
        month = _next_month(month)
        step = _step(loan, offset, terms.annual_rate_percent, terms.monthly_repayment_cents, surplus)
        label = month.strftime("%Y-%m")
        empty = empty or (label if step.short else None)
        loan, offset, total = step.loan, step.offset, total + step.interest
        points.append(ProjectionPoint(month=label, loan_cents=loan, offset_cents=offset))
        covered = covered or (label if offset >= loan else None)
    return LoanProjection(
        points=points, covered_month=covered, paid_off_month=points[-1].month if loan <= 0 else None,
        offset_empty_month=empty, total_interest_cents=total,
        interest_without_offset_cents=_interest_without_offset(
            loan_cents, terms.annual_rate_percent, terms.monthly_repayment_cents),
    )
