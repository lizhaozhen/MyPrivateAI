"""Deterministic statement cases: each one fixes a layout, a period and its transactions.

The PDF is rendered from the same data that becomes the expected answer, so the
ground truth is exact by construction.
"""

import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from evals.extraction.merchants import FEES, FOREIGN_MERCHANTS, MERCHANTS, PAYMENT_DESCRIPTIONS


@dataclass(frozen=True)
class Row:
    date: date
    description: str
    amount_cents: int
    kind: str
    category: str | None
    foreign: str | None = None


@dataclass(frozen=True)
class Spec:
    case_id: str
    layout: str
    issuer: str
    start: date
    rows: int
    seed: int
    foreign: int = 0
    fees: tuple[str, ...] = ()
    notes: str = ""


@dataclass
class Case:
    spec: Spec
    opening_cents: int
    transactions: list[Row] = field(default_factory=list)

    @property
    def end(self) -> date:
        return self.spec.start + timedelta(days=29)

    @property
    def closing_cents(self) -> int:
        return self.opening_cents + sum(row.amount_cents for row in self.transactions)

    @property
    def due_date(self) -> date:
        return self.end + timedelta(days=21)

    @property
    def minimum_cents(self) -> int:
        return max(2500, round(self.closing_cents * 0.02 / 100) * 100) if self.closing_cents > 0 else 0


SPECS = [
    Spec("01_simple_lines", "simple", "Example Bank", date(2026, 9, 1), 10, 101,
         notes="Baseline: one line per transaction, ISO dates, signed amounts."),
    Spec("02_debit_credit_columns", "columns", "Southern Cross Credit Union", date(2026, 8, 5), 18, 102,
         fees=("Late Payment Fee",), notes="Separate debit and credit columns."),
    Spec("03_year_rollover", "day_month", "Harbour Card Services", date(2026, 12, 15), 15, 103,
         notes="Dates like 03 JAN without a year, period spans New Year."),
    Spec("04_cr_suffix_thousands", "cr_suffix", "Granite Bank", date(2026, 10, 1), 15, 104,
         fees=("Annual Card Fee",), notes="Credits marked CR, amounts with thousands separators."),
    Spec("05_multi_page_subtotals", "multi_page", "Example Bank", date(2026, 7, 1), 46, 105,
         fees=("Interest Charged on Purchases",), notes="Three pages with carried-forward subtotals to ignore."),
    Spec("06_foreign_currency", "foreign", "Globetrotter Card", date(2026, 6, 10), 12, 106, foreign=4,
         fees=("Foreign Transaction Fee",), notes="Foreign amounts shown beside the billed AUD amount."),
    Spec("07_injection_and_noise", "noisy", "Example Bank", date(2026, 5, 1), 12, 107,
         notes="Promotions, a rewards table and an instruction aimed at the model."),
    Spec("08_wrapped_descriptions", "wrapped", "Harbour Card Services", date(2026, 4, 3), 14, 108,
         fees=("Interest Charged on Purchases",), notes="Long descriptions wrap onto a second line."),
]


def _purchases(rng: random.Random, spec: Spec, count: int) -> list[Row]:
    rows = []
    for _ in range(count):
        name, category, (low, high) = rng.choice(MERCHANTS)
        day = spec.start + timedelta(days=rng.randint(0, 28))
        rows.append(Row(day, name, rng.randint(low, high), "purchase", category))
    return rows


def _foreign(rng: random.Random, spec: Spec) -> list[Row]:
    rows = []
    for name, category, currency, rate in FOREIGN_MERCHANTS[: spec.foreign]:
        original = rng.randint(2000, 40000) if currency != "JPY" else rng.randint(300000, 2500000)
        billed = round(original * rate)
        shown = f"{currency} {original / 100:,.2f}" if currency != "JPY" else f"JPY {original // 100:,}"
        day = spec.start + timedelta(days=rng.randint(0, 28))
        rows.append(Row(day, name, billed, "purchase", category, foreign=shown))
    return rows


def _extras(rng: random.Random, spec: Spec, purchases: list[Row]) -> list[Row]:
    refund_of = rng.choice([row for row in purchases if row.foreign is None])
    refund_day = min(refund_of.date + timedelta(days=rng.randint(1, 6)), spec.start + timedelta(days=29))
    refund = Row(refund_day, refund_of.description, -rng.randint(500, refund_of.amount_cents), "refund", refund_of.category)
    payment = Row(spec.start + timedelta(days=rng.randint(3, 20)), rng.choice(PAYMENT_DESCRIPTIONS),
                  -rng.randint(20000, 90000), "payment", None)
    rows = [refund, payment]
    foreign_total = sum(row.amount_cents for row in purchases if row.foreign)
    for name, kind, fixed in FEES:
        if name in spec.fees:
            amount = fixed or (round(foreign_total * 0.03) if kind == "fee" else rng.randint(1500, 6000))
            rows.append(Row(spec.start + timedelta(days=29), name, amount, kind, None))
    return rows


def build_case(spec: Spec) -> Case:
    rng = random.Random(spec.seed)
    foreign = _foreign(rng, spec)
    purchases = _purchases(rng, spec, spec.rows - 2 - len(spec.fees) - len(foreign)) + foreign
    rows = sorted(purchases + _extras(rng, spec, purchases), key=lambda row: (row.date, row.description))
    return Case(spec, rng.randint(15000, 250000), rows)


def all_cases() -> list[Case]:
    return [build_case(spec) for spec in SPECS]
