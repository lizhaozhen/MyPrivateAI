import json

import pytest

from app.billing import extraction
from app.ingestion.parser import ParsedPage
from app.billing.schemas import AnalysisDraft, SavedStatement, TransactionDraft
from app.billing.store import list_statements
from app.billing.transaction_categories import categorize_saved_transactions
from app.core import database as db_module
from app.documents import service


@pytest.mark.parametrize(("description", "kind", "expected"), [
    ("COLES EXPRESS 42", "purchase", "transport"),
    ("WOOLWORTHS 123", "purchase", "groceries"),
    ("KUMON MATH TUITION", "purchase", "education"),
    ("NETFLIX.COM", "purchase", "others"),
    ("AGL NATURAL GAS", "purchase", "utilities"),
    ("AGL ELECTRICITY", "purchase", "utilities"),
    ("ORIGIN ENERGY", "purchase", "utilities"),
    ("TASWATER", "purchase", "utilities"),
    ("AUSSIE BROADBAND", "purchase", "utilities"),
    ("METRO TASMANIA", "purchase", "transport"),
    ("FUELLED CAFE", "purchase", "eating_out"),
    ("ALDI", "refund", "groceries"),
    ("BPAY REPAYMENT", "payment", None),
])
def test_classification_keeps_original_transaction(description, kind, expected):
    row = {"description": description, "kind": kind, "excerpt": description,
           "amount_cents": -1250 if kind in {"refund", "payment"} else 1250,
           "page_number": 2, "source_matched": True}
    analysis = _analysis(row)
    result = categorize_saved_transactions(analysis)
    assert result.balance_difference_cents == 5
    assert result.transactions[0].model_dump(exclude={"category"}) == analysis.transactions[0].model_dump(exclude={"category"})
    assert result.transactions[0].category == expected


def _analysis(row):
    return AnalysisDraft(
        summary={"kind": "credit_card_statement"}, summary_pages=[1],
        transactions=[TransactionDraft.model_validate(row)], balance_difference_cents=5,
    )


def test_statement_list_leaves_legacy_json_as_is(tmp_path, monkeypatch, new_customer):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.db")
    owner, _ = new_customer()
    with db_module.database(write=True) as db:
        db.execute(
            "INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("legacy", "legacy.pdf", 1000, "parsed", "2026-11-01", "credit_card_statement", owner),
        )
    analysis = _analysis({
        "description": "KUMON", "kind": "purchase", "excerpt": "KUMON 12.50",
        "amount_cents": 1250, "page_number": 1, "source_matched": True,
    })
    statement = SavedStatement(document_id="legacy", filename="legacy.pdf", analysis=analysis)
    persisted = statement.model_dump(mode="json")
    persisted["analysis"]["transactions"][0].pop("category")
    path = tmp_path / "finance" / "statements" / "legacy.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(persisted))
    assert list_statements(owner) == []
    assert json.loads(path.read_text()) == persisted
    with db_module.database(write=True) as db:
        assert db.execute("SELECT COUNT(*) FROM credit_card_statements").fetchone()[0] == 0



@pytest.mark.parametrize(("category", "expected"), [
    ("health", "health"),
    ("made_up", "others"),
    (None, "others"),
])
def test_analysis_requests_categories_and_validates_ai_choice(monkeypatch, category, expected):
    results = iter([
        '{"kind":"credit_card_statement","opening_balance_cents":0,"closing_balance_cents":1250}',
        json.dumps({"transactions": [{
            "description": "SAMPLE", "amount_cents": 1250, "kind": "purchase",
            "excerpt": "SAMPLE 12.50", "category": category,
        }]}),
    ])
    prompts = []

    def model(prompt):
        prompts.append(prompt)
        return next(results)

    monkeypatch.setattr(extraction, "generate_json", model)
    result = extraction.analyze_pages([ParsedPage(1, "SAMPLE 12.50")])
    assert "Transport & Vehicles" in prompts[1]
    assert '"eating_out"' in prompts[1]
    assert result.transactions[0].category == expected
    assert result.balance_difference_cents == 0
