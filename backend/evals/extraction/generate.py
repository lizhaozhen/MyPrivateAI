"""Write the evaluation statements and their expected answers.

    cd backend && .venv/bin/python -m evals.extraction.generate

Output is deterministic and committed under evals/extraction/data, so every run scores the same files.
"""

import json
from pathlib import Path

from evals.extraction.cases import Case, all_cases
from evals.extraction.render import render_case

DATA_DIR = Path(__file__).parent / "data"


def expected(case: Case) -> dict:
    spec = case.spec
    return {
        "case_id": spec.case_id,
        "layout": spec.layout,
        "notes": spec.notes,
        "summary": {
            "kind": "credit_card_statement",
            "currency": "AUD",
            "period_start": spec.start.isoformat(),
            "period_end": case.end.isoformat(),
            "due_date": case.due_date.isoformat(),
            "amount_due_cents": case.closing_cents,
            "minimum_payment_cents": case.minimum_cents,
            "opening_balance_cents": case.opening_cents,
            "closing_balance_cents": case.closing_cents,
        },
        "transactions": [
            {"date": row.date.isoformat(), "description": row.description, "amount_cents": row.amount_cents,
             "kind": row.kind, "category": row.category}
            for row in case.transactions
        ],
    }


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    for case in all_cases():
        render_case(case, DATA_DIR / f"{case.spec.case_id}.pdf")
        truth = json.dumps(expected(case), indent=2) + "\n"
        (DATA_DIR / f"{case.spec.case_id}.json").write_text(truth, encoding="utf-8")
        print(f"{case.spec.case_id}: {len(case.transactions)} transactions")


if __name__ == "__main__":
    main()
