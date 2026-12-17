"""Roll credit card transactions and manual expenses up into calendar-month spending totals."""

import re
from collections import Counter
from collections.abc import Container
from datetime import date

from pydantic import BaseModel, Field

from app.billing.schemas import SavedStatement, TransactionDraft
from app.core.errors import InvalidInputError
from app.finance.expenses import ManualExpenseInput
from app.finance.schedule import occurrences

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
SPENDING_KINDS = {"purchase", "refund"}
CHARGE_KINDS = {"fee", "interest"}


class MonthSummary(BaseModel):
    month: str = Field(description="Calendar month as YYYY-MM.")
    currency: str | None
    spending_cents: int = Field(description="Card spending plus manual expenses.")
    card_spending_cents: int = Field(default=0, description="Credit card purchases minus refunds.")
    manual_spending_cents: int = Field(default=0, description="Manual expenses due this month, up to today.")
    fees_cents: int = Field(default=0, description="Card fees and interest charged.")
    payments_cents: int = Field(default=0, description="Repayments made to the card, as a positive amount.")
    categories: dict[str, int] = Field(default_factory=dict, description="Total spending by category ID.")
    card_categories: dict[str, int] = Field(default_factory=dict, description="Credit card spending by category ID.")
    manual_categories: dict[str, int] = Field(default_factory=dict, description="Manual expenses by category ID.")
    transaction_count: int = Field(default=0, description="Card transactions plus manual expense payments.")


class MonthlySummary(BaseModel):
    months: list[MonthSummary]
    undated_transactions: int = 0
    duplicate_transactions: int = 0


def _unique_rows(statements: list[SavedStatement]) -> tuple[list[tuple[TransactionDraft, str | None]], int]:
    """Count a transaction repeated across statements once, but keep repeats within one statement."""
    kept: Counter = Counter()
    rows, duplicates = [], 0
    for statement in statements:
        seen: Counter = Counter()
        for row in statement.analysis.transactions:
            key = (row.date, row.description, row.amount_cents, row.kind)
            seen[key] += 1
            if seen[key] > kept[key]:
                kept[key] += 1
                rows.append((row, statement.analysis.summary.currency))
            else:
                duplicates += 1
    return rows, duplicates


def _add_category(month: MonthSummary, source: dict[str, int], category: str, cents: int) -> None:
    month.categories[category] = month.categories.get(category, 0) + cents
    source[category] = source.get(category, 0) + cents


def _add_card_row(month: MonthSummary, row: TransactionDraft) -> None:
    month.transaction_count += 1
    if row.kind in SPENDING_KINDS:
        month.card_spending_cents += row.amount_cents
        _add_category(month, month.card_categories, row.category or "others", row.amount_cents)
    elif row.kind in CHARGE_KINDS:
        month.fees_cents += row.amount_cents
    elif row.kind == "payment":
        month.payments_cents -= row.amount_cents


def _add_manual(month: MonthSummary, expense: ManualExpenseInput, valid: Container[str]) -> None:
    month.transaction_count += 1
    month.manual_spending_cents += expense.amount_cents
    category = expense.category if expense.category in valid else "others"
    _add_category(month, month.manual_categories, category, expense.amount_cents)


def _check_month(value: str | None, name: str) -> None:
    if value is not None and not re.match(MONTH_PATTERN, value):
        raise InvalidInputError(f"{name} must use the YYYY-MM format.")


def summarize_months(
    statements: list[SavedStatement], start: str | None = None, end: str | None = None, *,
    expenses: list[ManualExpenseInput] = (), valid_categories: Container[str] | None = None,
    today: date | None = None,
) -> MonthlySummary:
    """Card rows count in the month of their transaction date; manual expenses on each due date up to today."""
    _check_month(start, "start")
    _check_month(end, "end")
    months: dict[tuple[str, str | None], MonthSummary] = {}

    def month_for(day: date, currency: str | None) -> MonthSummary | None:
        key = (day.strftime("%Y-%m"), currency)
        if (start and key[0] < start) or (end and key[0] > end):
            return None
        if key not in months:
            months[key] = MonthSummary(month=key[0], currency=currency, spending_cents=0)
        return months[key]

    rows, duplicates = _unique_rows(statements)
    undated = 0
    for row, currency in rows:
        if not isinstance(row.date, date):
            undated += 1
        elif (month := month_for(row.date, currency)) is not None:
            _add_card_row(month, row)
    valid = valid_categories if valid_categories is not None else {expense.category for expense in expenses}
    for expense in expenses:
        for due in occurrences(expense.frequency, expense.start_date, expense.end_date, today or date.today()):
            if (month := month_for(due, expense.currency)) is not None:
                _add_manual(month, expense, valid)
    summaries = sorted(months.values(), key=lambda m: (m.month, m.currency or ""))
    for month in summaries:
        month.spending_cents = month.card_spending_cents + month.manual_spending_cents
    return MonthlySummary(months=summaries, undated_transactions=undated, duplicate_transactions=duplicates)
