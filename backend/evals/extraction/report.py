"""Turn saved runs into Markdown tables.

    cd backend && .venv/bin/python -m evals.extraction.report evals/extraction/results/*.json
"""

import json
import sys
from pathlib import Path


def _ratio(part: float, whole: float) -> float | None:
    return part / whole if whole else None


def aggregate(cases: list[dict]) -> dict:
    total = lambda key: sum(case[key] for case in cases)  # noqa: E731
    matched, statements = total("matched"), len(cases)
    tokens = [case.get("input_tokens", 0) + case.get("output_tokens", 0) for case in cases]
    return {
        "statements": statements,
        "row_recall": _ratio(matched, total("expected_rows")),
        "row_precision": _ratio(matched, total("predicted_rows")),
        "exact_amount": _ratio(total("amount_exact"), total("expected_rows")),
        "sign": _ratio(total("direction"), matched),
        "date": _ratio(total("date"), matched),
        "kind": _ratio(total("kind"), matched),
        "category": _ratio(total("categories_agreed"), total("category_rows")),
        "summary_fields": _ratio(total("summary_fields_correct"), total("summary_fields")),
        "balanced": _ratio(sum(case["balance_reconciled"] for case in cases), statements),
        "perfect": _ratio(sum(case["perfect"] for case in cases), statements),
        "failed": sum(case["failed"] for case in cases),
        "duplicates": total("duplicates"),
        "seconds": _ratio(sum(case.get("seconds", 0) for case in cases), statements),
        "tokens": _ratio(sum(tokens), statements) if any(tokens) else None,
    }


def _percent(value: float | None) -> str:
    return "–" if value is None else f"{value:.0%}" if value in (0, 1) else f"{value:.1%}"


COLUMNS = (
    ("Row recall", "row_recall", _percent), ("Row precision", "row_precision", _percent),
    ("Exact amount", "exact_amount", _percent), ("Sign", "sign", _percent), ("Date", "date", _percent),
    ("Category", "category", _percent), ("Summary fields", "summary_fields", _percent),
    ("Balances reconcile", "balanced", _percent), ("Perfect statements", "perfect", _percent),
    ("Failed", "failed", str), ("Seconds / statement", "seconds", lambda v: "–" if v is None else f"{v:.1f}"),
    ("Tokens / statement", "tokens", lambda v: "–" if v is None else f"{v:,.0f}"),
)


def summary_table(runs: list[dict]) -> str:
    head = "| Model | " + " | ".join(title for title, _, _ in COLUMNS) + " |"
    rule = "| --- |" + " ---: |" * len(COLUMNS)
    lines = [head, rule]
    for run in runs:
        stats = aggregate(run["cases"])
        cells = [show(stats[key]) for _, key, show in COLUMNS]
        lines.append(f"| {run['provider']} `{run['model']}` | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def case_table(run: dict) -> str:
    lines = [
        f"**{run['provider']} `{run['model']}`**", "",
        "| Case | Expected rows | Found | Matched | Exact amounts | Summary fields | Reconciles | Seconds |",
        "| --- | ---: | ---: | ---: | ---: | ---: | :---: | ---: |",
    ]
    for case in run["cases"]:
        status = "failed" if case["failed"] else ("yes" if case["balance_reconciled"] else "no")
        lines.append(
            f"| {case['case_id']} | {case['expected_rows']} | {case['predicted_rows']} | {case['matched']} | "
            f"{case['amount_exact']} | {case['summary_fields_correct']}/{case['summary_fields']} | {status} | {case.get('seconds', 0):.1f} |"
        )
    return "\n".join(lines)


def main(paths: list[str]) -> None:
    runs = [json.loads(Path(path).read_text(encoding="utf-8")) for path in paths]
    print(summary_table(runs))
    for run in runs:
        print("\n" + case_table(run))


if __name__ == "__main__":
    main(sys.argv[1:])
