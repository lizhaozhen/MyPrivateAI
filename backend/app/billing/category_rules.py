import json

from app.billing.category_settings import CategorySettings, description_key
from app.billing.schemas import AnalysisDraft
from app.billing.transaction_categories import CATEGORIES, normalize_category


def category_prompt(settings: CategorySettings) -> str:
    catalog = {
        key: {"label": name, **({"examples": CATEGORIES[key]["examples"]} if key in CATEGORIES else {})}
        for key, name in settings.categories.items()
    }
    return (
        "For each purchase or refund, use one category ID from this catalog. "
        "Use others if the description is insufficient. For other transaction types return null. "
        "Category IDs and examples: " + json.dumps(catalog)
    )


def apply_category_settings(analysis: AnalysisDraft, settings: CategorySettings) -> AnalysisDraft:
    rows = []
    for row in analysis.transactions:
        category = normalize_category(row.kind, row.category, settings.categories)
        rule = settings.rules.get(description_key(row.description))
        if category is not None and rule is not None:
            if not row.category_overridden or row.category_override_revision < rule.revision:
                category = rule.category
        rows.append(row.model_copy(update={"category": category}))
    return analysis.model_copy(update={"transactions": rows})
