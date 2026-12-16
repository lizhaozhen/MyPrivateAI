import json

import pymupdf
import pytest
from fastapi.testclient import TestClient

from app.billing import extraction, upload
from app.core import database as db_module
from app.documents import service
from app.main import app

ROW = "28 Nov 2026  HARBOUR INTERNET  79.00"


@pytest.fixture(autouse=True)
def isolated_library(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(service, "DOCUMENTS_DIR", tmp_path / "documents")
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "myprivateai.sqlite3")
    monkeypatch.setattr(service, "get_indexed_document_ids", lambda *_: set())
    monkeypatch.setattr(upload, "LLM_PROVIDER", "openai")


def _pdf():
    with pymupdf.open() as document:
        document.new_page().insert_text((72, 72), "Credit card statement\n" + ROW)
        return document.tobytes()


def _post():
    with TestClient(app) as client:
        return client.post(
            "/api/documents/analyze",
            files={"file": ("upload.pdf", _pdf(), "application/pdf")},
        )


def test_extracts_statement_as_review_draft(monkeypatch):
    results = iter([
        {"kind": "credit_card_statement", "currency": "AUD",
         "opening_balance_cents": 100, "closing_balance_cents": 8000},
        {"transactions": [{
            "date": "2026-11-28", "description": "HARBOUR INTERNET",
            "amount_cents": 7900, "kind": "purchase", "excerpt": ROW,
        }]},
    ])

    def fake_model(prompt):
        assert " ".join(ROW.split()) in " ".join(prompt.split())
        return json.dumps(next(results))

    monkeypatch.setattr(extraction, "generate_json", fake_model)
    response = _post()
    assert response.status_code == 201
    draft = response.json()["analysis"]
    assert draft["review_required"] is True
    assert draft["balance_difference_cents"] == 0
    assert draft["transactions"][0]["source_matched"] is True
    assert draft["transactions"][0]["page_number"] == 1
    document = response.json()["document"]
    assert document["filename"] == "upload.pdf"
    assert document["document_type"] == "credit_card_statement"
    assert (service.DOCUMENTS_DIR / f"{document['id']}.pdf").exists()
    with TestClient(app, cookies=response.cookies) as client:
        assert client.get("/api/documents").json() == [document]


def test_other_documents_skip_transaction_extraction(monkeypatch):
    results = iter(['{"kind":"other"}'])
    monkeypatch.setattr(extraction, "generate_json", lambda _: next(results))
    response = _post()
    assert response.status_code == 201
    assert response.json()["analysis"]["summary"]["kind"] == "other"
    assert response.json()["analysis"]["transactions"] == []
    with TestClient(app, cookies=response.cookies) as client:
        assert client.get("/api/bills/statements").json() == []


def test_invalid_model_output_is_not_a_draft(monkeypatch):
    monkeypatch.setattr(extraction, "generate_json", lambda _: "invalid JSON")
    response = _post()
    assert response.status_code == 201
    result = response.json()
    assert result["analysis"] is None
    assert result["analysis_error"] == "The model returned invalid document analysis."
    with TestClient(app, cookies=response.cookies) as client:
        assert client.get("/api/documents").json() == [result["document"]]


def test_remote_ollama_is_not_contacted(monkeypatch):
    monkeypatch.setattr(upload, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(upload, "LLM_BASE_URL", "https://example.com")
    monkeypatch.setattr(extraction, "generate_json", lambda _: pytest.fail("Model must not run"))
    response = _post()
    assert response.status_code == 201
    assert response.json()["analysis"] is None
    assert "local Ollama" in response.json()["analysis_error"]


def test_draft_exposes_unmatched_source_and_balance_difference(monkeypatch):
    results = iter([
        '{"kind":"credit_card_statement","opening_balance_cents":0,'
        '"closing_balance_cents":7900}',
        '{"transactions":[{"description":"MISSING SOURCE","amount_cents":7000,'
        '"kind":"purchase","excerpt":"MISSING SOURCE 70.00"}]}',
    ])
    monkeypatch.setattr(extraction, "generate_json", lambda _: next(results))
    response = _post()
    assert response.status_code == 201
    draft = response.json()["analysis"]
    assert draft["balance_difference_cents"] == 900
    assert draft["transactions"][0]["source_matched"] is False
    assert draft["review_required"] is True


def test_configured_openai_receives_extracted_text(monkeypatch):
    import httpx2

    from app.providers import openai_api

    monkeypatch.setattr(openai_api, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(openai_api, "LLM_API_KEY", "test-placeholder")
    monkeypatch.setattr(openai_api, "LLM_BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setattr(openai_api, "LLM_MODEL", "test-model")

    def fake_post(url, headers, json, timeout):
        assert url == "https://api.openai.com/v1/responses"
        assert json["model"] == "test-model"
        assert json["store"] is False
        assert " ".join(ROW.split()) in " ".join(json["input"].split())
        assert json["text"]["format"]["type"] == "json_object"
        return httpx2.Response(
            200, json={"output_text": '{"kind":"other"}'},
            request=httpx2.Request("POST", url),
        )

    monkeypatch.setattr(openai_api.httpx2, "post", fake_post)
    response = _post()
    assert response.status_code == 201
    assert response.json()["analysis"]["summary"]["kind"] == "other"


def test_analyzes_existing_document_without_creating_a_copy(monkeypatch):
    monkeypatch.setattr(extraction, "generate_json", lambda _: '{"kind":"other"}')
    with TestClient(app) as client:
        uploaded = client.post(
            "/api/documents", files={"file": ("saved.pdf", _pdf(), "application/pdf")},
        )
        document = uploaded.json()
        result = client.post(f"/api/documents/{document['id']}/analyze")
        assert result.status_code == 200
        assert result.json()["document"] == {**document, "document_type": "other"}
        assert result.json()["analysis"]["summary"]["kind"] == "other"
        assert client.get("/api/documents").json() == [result.json()["document"]]
        assert client.post("/api/documents/missing/analyze").status_code == 404


@pytest.mark.parametrize("kind", ["resume", "identity_document", "bank_statement"])
def test_non_bill_document_types_are_classified_and_persisted(monkeypatch, kind):
    results = iter([json.dumps({"kind": kind})])
    monkeypatch.setattr(extraction, "generate_json", lambda _: next(results))
    response = _post()
    document = response.json()["document"]
    assert document["document_type"] == kind
    with TestClient(app, cookies=response.cookies) as client:
        assert client.get("/api/documents").json() == [document]


def test_analyse_saves_updates_and_cascades_on_document_delete(monkeypatch):
    transactions = json.dumps({"transactions": [{
        "kind": "purchase", "description": "HARBOUR INTERNET", "amount_cents": 7900, "excerpt": ROW,
    }]})
    results = iter([
        '{"kind":"credit_card_statement","currency":"AUD","closing_balance_cents":7900}', transactions,
        '{"kind":"credit_card_statement","currency":"AUD","closing_balance_cents":8900}', transactions,
    ])
    monkeypatch.setattr(extraction, "generate_json", lambda _: next(results))
    response = _post()
    uploaded = response.json()
    document_id = uploaded["document"]["id"]
    with TestClient(app, cookies=response.cookies) as client:
        statement, = client.get("/api/bills/statements").json()
        assert statement["document_id"] == document_id
        assert statement["analysis"] == uploaded["analysis"]
        analysed = client.post(f"/api/documents/{document_id}/analyze").json()
        statement, = client.get("/api/bills/statements").json()
        assert statement["analysis"] == analysed["analysis"]
        assert statement["analysis"]["summary"]["closing_balance_cents"] == 8900
        with db_module.database(write=True) as db:
            assert db.execute("SELECT COUNT(*) FROM credit_card_transactions").fetchone()[0] == 1
        assert not (service.DATA_DIR / "finance" / "statements").exists()

        monkeypatch.setattr(service, "delete_document_vectors", lambda _: None)
        assert client.delete(f"/api/documents/{document_id}").status_code == 204
        assert client.get("/api/bills/statements").json() == []
    with db_module.database(write=True) as db:
        assert db.execute("SELECT COUNT(*) FROM credit_card_statements").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM credit_card_transactions").fetchone()[0] == 0
