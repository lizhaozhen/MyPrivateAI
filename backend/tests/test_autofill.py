import json

import pytest
from fastapi.testclient import TestClient

from app.core import database as db_module
from app.jobs import autofill
from app.main import app
from app.providers import openai_api


@pytest.fixture
def customer_cookies(tmp_path, monkeypatch, new_customer):
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    _, cookies = new_customer()
    return cookies


def test_autofill_suggestions_are_grounded_and_match_submitted_fields(monkeypatch, customer_cookies):
    chunks = [{
        "metadata": {"document_id": "resume-1", "filename": "resume.pdf", "page_number": 1},
        "text": "Email: andy@example.test", "distance": 0.1,
    }]
    monkeypatch.setattr(autofill, "search_chunks", lambda _customer, _query, _limit: chunks)
    answer = {"suggestions": [
        {"field_id": "field-0", "value": "andy@example.test", "source_refs": [1]},
        {"field_id": "field-99", "value": "unexpected", "source_refs": [1]},
    ]}
    monkeypatch.setattr(autofill, "generate_json", lambda _prompt: json.dumps(answer))

    with TestClient(app, cookies=customer_cookies) as client:
        response = client.post("/api/autofill/suggest", json={
            "fields": [{"id": "field-0", "label": "Email", "field_type": "email"}],
        })

    assert response.status_code == 200
    payload = response.json()
    assert payload["suggestions"] == [{
        "field_id": "field-0", "value": "andy@example.test", "source_refs": [1],
    }]
    assert payload["citations"][0]["filename"] == "resume.pdf"


def test_autofill_returns_empty_when_no_profile_chunks_exist(monkeypatch, customer_cookies):
    monkeypatch.setattr(autofill, "search_chunks", lambda _customer, _query, _limit: [])
    monkeypatch.setattr(autofill, "generate_json", lambda _prompt: "should not be called")

    with TestClient(app, cookies=customer_cookies) as client:
        response = client.post("/api/autofill/suggest", json={
            "fields": [{"id": "field-0", "label": "Email", "field_type": "email"}],
        })

    assert response.status_code == 200
    assert response.json()["suggestions"] == []
    assert "No indexed profile" in response.json()["message"]


def test_generate_json_uses_openai_json_response_format(monkeypatch):
    captured = {}

    def fake_post(url, headers, json, timeout):
        captured.update(json)
        import httpx2
        request = httpx2.Request("POST", url)
        return httpx2.Response(200, json={"output_text": "{\"suggestions\":[]}"}, request=request)

    monkeypatch.setattr(openai_api, "LLM_API_KEY", "test-key")
    monkeypatch.setattr(openai_api.httpx2, "post", fake_post)

    assert openai_api.generate_json("Return JSON") == '{"suggestions":[]}'
    assert captured["text"]["format"]["type"] == "json_object"
