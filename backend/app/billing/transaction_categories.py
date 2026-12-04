import json
import re
from collections.abc import Container
from pathlib import Path

from app.billing.schemas import AnalysisDraft, TransactionDraft


CATEGORIES = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))
LEGACY_CATEGORIES = {
    "fuel": "transport",
    "electricity": "utilities",
    "gas": "utilities",
    "water": "utilities",
    "internet": "utilities",
    "subscriptions": "others",
    "uncategorised": "others",
}
LEGACY_RULES = (
    ("transport", r"coles express|ampol|caltex|petrol|fuel|bp|uber trip|taxi|metro tasmania|linkt|toll|parking|car insurance|vehicle registration"),
    ("education", r"school|tuition|tutoring|tutor|kumon|music lessons|swim school|swimming lessons"),
    ("groceries", r"woolworths|woolies|coles|aldi|iga|supermarket|grocery"),
    ("utilities", r"agl|origin energy|aurora energy|taswater|nbn|aussie broadband|electricity|natural gas|internet"),
    ("eating_out", r"cafe|restaurant|takeaway|uber eats|doordash"),
    ("health", r"pharmacy|chemist warehouse|medibank|health insurance"),
)
LEGACY_PATTERNS = [(category, re.compile(r"\b(?:" + words + r")\b")) for category, words in LEGACY_RULES]


def normalize_category(kind: str, category: str | None, valid: Container[str] = CATEGORIES) -> str | None:
    if kind not in {"purchase", "refund"}:
        return None
    return category if category in valid else "others"


def _legacy_category(row: TransactionDraft, valid: Container[str]) -> str | None:
    if row.category is not None or row.kind not in {"purchase", "refund"}:
        return normalize_category(row.kind, LEGACY_CATEGORIES.get(row.category, row.category), valid)
    description = " ".join(re.findall(r"[a-z0-9]+", row.description.lower()))
    return next((category for category, pattern in LEGACY_PATTERNS if category in valid and pattern.search(description)), "others")


def categorize_saved_transactions(analysis: AnalysisDraft, valid: Container[str] = CATEGORIES) -> AnalysisDraft:
    transactions = [row.model_copy(update={"category": _legacy_category(row, valid)}) for row in analysis.transactions]
    return analysis.model_copy(update={"transactions": transactions})
