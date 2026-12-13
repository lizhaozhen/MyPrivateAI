"""The fictional credit card statement shared by the PDF generator and the fake model."""

SUMMARY = {
    "kind": "credit_card_statement",
    "issuer": "Example Bank",
    "currency": "AUD",
    "period_start": "2026-11-01",
    "period_end": "2026-11-30",
    "due_date": "2026-12-21",
    "amount_due_cents": 15770,
    "minimum_payment_cents": 2500,
    "opening_balance_cents": 30000,
    "closing_balance_cents": 15770,
}

TRANSACTIONS = [
    {"date": "2026-11-03", "description": "Corner Grocer", "amount_cents": 4520,
     "kind": "purchase", "category": "groceries", "excerpt": "2026-11-03 Corner Grocer 45.20"},
    {"date": "2026-11-10", "description": "City Transit", "amount_cents": 1250,
     "kind": "purchase", "category": "transport", "excerpt": "2026-11-10 City Transit 12.50"},
    {"date": "2026-11-15", "description": "Payment received", "amount_cents": -20000,
     "kind": "payment", "category": None, "excerpt": "2026-11-15 Payment received -200.00"},
]

STATEMENT_LINES = [
    "Example Bank Credit Card Statement",
    "Fictional test document. Not a real account.",
    "Statement period 2026-11-01 to 2026-11-30",
    "Opening balance AUD 300.00",
    "Closing balance AUD 157.70",
    "Amount due AUD 157.70 by 2026-12-21. Minimum payment AUD 25.00",
    "Transactions",
    *(row["excerpt"] for row in TRANSACTIONS),
]
