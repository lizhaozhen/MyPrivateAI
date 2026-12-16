"""Compare one extraction with its expected answer and count what went right.

Rows are paired by description similarity plus a matching date or absolute amount, so a
row with the wrong sign or date still pairs and is counted as that error, not as missing.
"""

import re
from collections import Counter
from difflib import SequenceMatcher

MIN_DESCRIPTION_SIMILARITY = 0.6
SUMMARY_FIELDS = (
    "kind", "currency", "period_start", "period_end", "due_date", "amount_due_cents",
    "minimum_payment_cents", "opening_balance_cents", "closing_balance_cents",
)
ROW_CHECKS = ("amount_exact", "direction", "date", "kind")


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def description_similarity(expected: str, predicted: str) -> float:
    wanted, found = tokens(expected), set(tokens(predicted))
    if not wanted:
        return 0.0
    contained = sum(token in found for token in wanted) / len(wanted)
    return max(contained, SequenceMatcher(None, " ".join(wanted), " ".join(tokens(predicted))).ratio())


def _pair_score(truth: dict, row: dict) -> float | None:
    similarity = description_similarity(truth["description"], row.get("description") or "")
    same_date = truth["date"] == row.get("date")
    same_size = abs(truth["amount_cents"]) == abs(row.get("amount_cents") or 0)
    if similarity < MIN_DESCRIPTION_SIMILARITY or not (same_date or same_size):
        return None
    return 2 * similarity + same_date + same_size


def match_rows(expected: list[dict], predicted: list[dict]) -> list[tuple[int, int]]:
    """Greedy best-first pairing; each expected and predicted row is used at most once."""
    candidates = []
    for i, truth in enumerate(expected):
        for j, row in enumerate(predicted):
            score = _pair_score(truth, row)
            if score is not None:
                candidates.append((score, i, j))
    used_truth, used_predicted, pairs = set(), set(), []
    for _, i, j in sorted(candidates, key=lambda item: (-item[0], item[1], item[2])):
        if i not in used_truth and j not in used_predicted:
            used_truth.add(i)
            used_predicted.add(j)
            pairs.append((i, j))
    return sorted(pairs)


def _row_key(row: dict) -> tuple:
    return row.get("date"), abs(row.get("amount_cents") or 0), " ".join(tokens(row.get("description") or ""))


def _duplicates(predicted: list[dict], matched: set[int]) -> int:
    seen = Counter(_row_key(predicted[j]) for j in matched)
    return sum(1 for j, row in enumerate(predicted) if j not in matched and seen[_row_key(row)])


def _row_checks(truth: dict, row: dict) -> dict[str, bool]:
    sign = lambda cents: (cents > 0) - (cents < 0)  # noqa: E731
    return {
        "amount_exact": row.get("amount_cents") == truth["amount_cents"],
        "direction": sign(row.get("amount_cents") or 0) == sign(truth["amount_cents"]),
        "date": row.get("date") == truth["date"],
        "kind": row.get("kind") == truth["kind"],
    }


def _summary_hits(expected: dict, predicted: dict) -> int:
    return sum(predicted.get(field) == expected[field] for field in SUMMARY_FIELDS)


def score_case(truth: dict, analysis: dict | None) -> dict:
    """analysis is AnalysisDraft.model_dump(mode="json"), or None when extraction failed."""
    expected = truth["transactions"]
    predicted = (analysis or {}).get("transactions", [])
    pairs = match_rows(expected, predicted)
    checks = Counter()
    categories = category_total = 0
    for i, j in pairs:
        checks.update(name for name, ok in _row_checks(expected[i], predicted[j]).items() if ok)
        if expected[i]["category"] is not None:
            category_total += 1
            categories += predicted[j].get("category") == expected[i]["category"]
    matched = {j for _, j in pairs}
    summary = _summary_hits(truth["summary"], (analysis or {}).get("summary", {}))
    result = {
        "case_id": truth["case_id"], "failed": analysis is None,
        "expected_rows": len(expected), "predicted_rows": len(predicted), "matched": len(pairs),
        "duplicates": _duplicates(predicted, matched),
        "categories_agreed": categories, "category_rows": category_total,
        "source_matched": sum(bool(row.get("source_matched")) for row in predicted),
        "summary_fields_correct": summary, "summary_fields": len(SUMMARY_FIELDS),
        "balance_reconciled": (analysis or {}).get("balance_difference_cents") == 0,
        **{name: checks[name] for name in ROW_CHECKS},
    }
    result["perfect"] = (
        not result["failed"] and result["matched"] == result["expected_rows"] == result["predicted_rows"]
        and result["amount_exact"] == result["date"] == result["matched"]
    )
    return result
