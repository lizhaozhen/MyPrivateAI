import json
from pathlib import Path

import pytest

from evals.extraction.cases import all_cases
from evals.extraction.generate import DATA_DIR, expected
from evals.extraction.report import aggregate, summary_table
from evals.extraction.scoring import description_similarity, score_case


@pytest.fixture
def truth() -> dict:
    return json.loads((DATA_DIR / "01_simple_lines.json").read_text(encoding="utf-8"))


def _analysis(truth: dict, rows: list[dict], balance: int | None = 0) -> dict:
    return {"summary": dict(truth["summary"]), "balance_difference_cents": balance,
            "transactions": [{**row, "source_matched": True} for row in rows]}


def test_committed_statements_match_their_definitions():
    for case in all_cases():
        stored = json.loads((DATA_DIR / f"{case.spec.case_id}.json").read_text(encoding="utf-8"))
        assert stored == expected(case), f"Run python -m evals.extraction.generate for {case.spec.case_id}"
        assert (DATA_DIR / f"{case.spec.case_id}.pdf").exists()


def test_every_case_balances_by_construction():
    for case in all_cases():
        assert case.closing_cents == case.opening_cents + sum(row.amount_cents for row in case.transactions)


def test_exact_answer_is_perfect(truth):
    result = score_case(truth, _analysis(truth, truth["transactions"]))
    rows = len(truth["transactions"])
    assert result["perfect"] and result["matched"] == rows == result["amount_exact"] == result["direction"]
    assert result["summary_fields_correct"] == result["summary_fields"]


def test_wrong_sign_still_pairs_but_counts_as_errors(truth):
    rows = [dict(row) for row in truth["transactions"]]
    rows[0]["amount_cents"] = -rows[0]["amount_cents"]
    result = score_case(truth, _analysis(truth, rows, balance=1234))
    assert result["matched"] == len(rows)
    assert result["amount_exact"] == result["direction"] == len(rows) - 1
    assert not result["perfect"] and not result["balance_reconciled"]


def test_missing_and_duplicated_rows(truth):
    rows = truth["transactions"][1:] + [truth["transactions"][1]]
    result = score_case(truth, _analysis(truth, rows))
    assert result["matched"] == len(truth["transactions"]) - 1
    assert result["predicted_rows"] == len(truth["transactions"]) and result["duplicates"] == 1


def test_failed_extraction_scores_nothing(truth):
    result = score_case(truth, None)
    assert result["failed"] and result["matched"] == 0 and not result["perfect"]


def test_longer_bank_description_still_matches():
    assert description_similarity("Laneway Espresso Bar", "LANEWAY ESPRESSO BAR MELBOURNE VIC AUS") == 1
    assert description_similarity("Laneway Espresso Bar", "Circuit Electronics") < 0.6


def test_aggregate_divides_by_the_right_totals(truth):
    exact = score_case(truth, _analysis(truth, truth["transactions"]))
    half = score_case(truth, _analysis(truth, truth["transactions"][:5], balance=None))
    stats = aggregate([exact, half])
    rows = len(truth["transactions"])
    assert stats["row_recall"] == (rows + 5) / (2 * rows)
    assert stats["row_precision"] == 1 and stats["perfect"] == 0.5 and stats["balanced"] == 0.5
    run = {"provider": "openai", "model": "test-model", "cases": [exact, half]}
    assert "`test-model`" in summary_table([run])


def test_run_case_with_a_scripted_model(monkeypatch, truth):
    from app.billing import extraction
    from evals.extraction import run

    rows = [{**row, "excerpt": f"{row['date']} {row['description']}"} for row in truth["transactions"]]
    replies = iter([json.dumps(truth["summary"]), json.dumps({"transactions": rows})])
    monkeypatch.setattr(extraction, "generate_json", lambda prompt: next(replies))
    result = run.run_case(Path(DATA_DIR / "01_simple_lines.pdf"), run.UsageCollector())
    assert result["perfect"] and result["error"] is None and result["balance_reconciled"]


def test_provider_usage_is_logged_without_content(caplog):
    from app.providers.usage import log_usage

    caplog.set_level("INFO", logger="myprivateai.provider")
    log_usage("openai", "responses", {"model": "m", "input": "secret text"}, {"usage": {"input_tokens": 12, "output_tokens": 3}})
    log_usage("ollama", "chat", {"model": "q"}, {"prompt_eval_count": 7, "eval_count": 2})
    log_usage("openai", "responses", {"model": "m"}, {})
    records = [record for record in caplog.records if record.getMessage() == "provider_usage"]
    assert [(r.provider, r.model, r.input_tokens, r.output_tokens) for r in records] == [("openai", "m", 12, 3), ("ollama", "q", 7, 2)]
    assert all("secret" not in str(record.__dict__) for record in records)
