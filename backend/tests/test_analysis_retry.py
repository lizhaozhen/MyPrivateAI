import json

import pytest

from app.billing import extraction
from app.core.errors import ProviderResponseError
from app.ingestion.parser import ParsedPage
from app.providers import openai_api


def test_openai_retries_truncated_json_with_more_tokens(monkeypatch):
    calls = []

    def generate(prompt, options, token_limit):
        calls.append(token_limit)
        if len(calls) == 1:
            return {
                "status": "incomplete",
                "incomplete_details": {"reason": "max_output_tokens"},
                "output_text": '{"transactions":[',
            }
        return {"status": "completed", "output_text": '{"transactions":[]}'}

    monkeypatch.setattr(openai_api, "_generate", generate)

    assert json.loads(openai_api.generate_json("Extract transactions")) == {"transactions": []}
    assert calls == [2400, 8000]


def test_analysis_retries_invalid_transaction_fields(monkeypatch):
    valid = {
        "description": "Example purchase", "amount_cents": 1250, "kind": "purchase",
        "excerpt": "Example purchase 12.50", "category": "shopping",
    }
    responses = iter([
        '{"kind":"credit_card_statement","opening_balance_cents":0,"closing_balance_cents":1250}',
        json.dumps({"transactions": [{**valid, "amount_cents": "12.50"}]}),
        json.dumps({"transactions": [valid]}),
    ])
    prompts = []

    def generate(prompt):
        prompts.append(prompt)
        return next(responses)

    monkeypatch.setattr(extraction, "generate_json", generate)
    draft = extraction.analyze_pages([ParsedPage(1, "Example purchase 12.50")])

    assert draft.transactions[0].amount_cents == 1250
    assert draft.balance_difference_cents == 0
    assert prompts[-1].startswith("Your previous response did not match")


def test_persistent_json_error_identifies_transaction_page(monkeypatch, caplog):
    responses = iter(['{"kind":"credit_card_statement"}', "partial", "partial"])
    monkeypatch.setattr(extraction, "generate_json", lambda _: next(responses))

    with pytest.raises(ProviderResponseError) as caught:
        extraction.analyze_pages([ParsedPage(4, "Example purchase 12.50")])

    assert caught.value.status_code == 502
    assert caught.value.detail == "Transaction extraction failed on page 4: the model returned invalid JSON."
    record = next(record for record in caplog.records if record.msg == "document_analysis_validation_failed")
    assert record.page_number == 4
    assert record.error_type == "json_invalid"
