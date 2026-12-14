"""Roll saved credit card transactions up into calendar-month spending totals."""

import re
from collections import Counter, defaultdict
from datetime import date

from pydantic import BaseModel, Field

from app.billing.schemas import SavedStatement, TransactionDraft
from app.core.errors import InvalidInputError

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"
SPENDING_KINDS = {"purchase", "refund"}
CHARGE_KINDS = {"fee", "interest"}


class MonthSummary(BaseModel):
    month: str = Field(description="Calendar month as YYYY-MM.")
    currency: str | None
    spending_cents: int = Field(description="Purchases minus refunds.")
    fees_cents: int = Field(description="Card fees and interest charged.")
    payments_cents: int = Field(description="Repayments made to the card, as a positive amount.")
    categories: dict[str, int] = Field(description="Net spending by category ID.")
    transaction_count: int


class MonthlySummary(BaseModel):
    months: list[MonthSummary]
    undated_transactions: int = 0
    duplicate_transactions: int = 0


def _unique_rows(statements: list[SavedStatement]) -> tuple[list[TransactionDraft], int]:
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
                rows.append(row)
            else:
                duplicates += 1
    return rows, duplicates


def _add(month: dict, row: TransactionDraft) -> None:
    month["transaction_count"] += 1
    if row.kind in SPENDING_KINDS:
        month["spending_cents"] += row.amount_cents
        category = row.category or "others"
        month["categories"][category] += row.amount_cents
    elif row.kind in CHARGE_KINDS:
        month["fees_cents"] += row.amount_cents
    elif row.kind == "payment":
        month["payments_cents"] -= row.amount_cents


def _check_month(value: str | None, name: str) -> None:
    if value is not None and not re.match(MONTH_PATTERN, value):
        raise InvalidInputError(f"{name} must use the YYYY-MM format.")


def summarize_months(
    statements: list[SavedStatement], start: str | None = None, end: str | None = None,
) -> MonthlySummary:
    _check_month(start, "start")
    _check_month(end, "end")
    currencies = {statement.document_id: statement.analysis.summary.currency for statement in statements}
    by_row = {id(row): currencies[s.document_id] for s in statements for row in s.analysis.transactions}
    rows, duplicates = _unique_rows(statements)
    months: dict[tuple[str, str | None], dict] = {}
    undated = 0
    for row in rows:
        if not isinstance(row.date, date):
            undated += 1
            continue
        key = (row.date.strftime("%Y-%m"), by_row[id(row)])
        if (start and key[0] < start) or (end and key[0] > end):
            continue
        month = months.setdefault(key, {
            "spending_cents": 0, "fees_cents": 0, "payments_cents": 0,
            "categories": defaultdict(int), "transaction_count": 0,
        })
        _add(month, row)
    summaries = [
        MonthSummary(month=month, currency=currency, **{**values, "categories": dict(values["categories"])})
        for (month, currency), values in sorted(months.items(), key=lambda item: (item[0][0], item[0][1] or ""))
    ]
    return MonthlySummary(months=summaries, undated_transactions=undated, duplicate_transactions=duplicates)
