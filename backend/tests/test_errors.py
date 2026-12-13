import httpx2
import pytest
from fastapi.testclient import TestClient

from app.billing import extraction
from app.core.errors import NotFoundError, ProviderRateLimitError, ServiceUnavailableError
from app.ingestion.parser import ParsedPage
from app.main import app
from app.providers import openai_api


def test_domain_errors_keep_the_http_error_shape(monkeypatch):
    def missing():
        raise NotFoundError("Document not found.")

    route = "/api/test-domain-error"
    app.add_api_route(route, missing)
    try:
        response = TestClient(app).get(route)
    finally:
        app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", None) != route]
    assert response.status_code == 404
    assert response.json() == {"detail": "Document not found."}


def test_openai_rate_limit_is_reported_as_429(monkeypatch):
    def fake_post(url, **_kwargs):
        request = httpx2.Request("POST", url)
        return httpx2.Response(429, json={"error": {"code": "rate_limit"}}, request=request)

    monkeypatch.setattr(openai_api, "LLM_API_KEY", "test-key")
    monkeypatch.setattr(openai_api.httpx2, "post", fake_post)
    with pytest.raises(ProviderRateLimitError) as caught:
        openai_api._request("responses", {}, "https://provider.test/v1")
    assert caught.value.status_code == 429


def test_page_errors_keep_their_original_type(monkeypatch):
    calls = []

    def generate(_prompt):
        calls.append(_prompt)
        if len(calls) == 1:
            return '{"kind":"credit_card_statement"}'
        raise ServiceUnavailableError("Ollama is down.")

    monkeypatch.setattr(extraction, "generate_json", generate)
    with pytest.raises(ServiceUnavailableError) as caught:
        extraction.analyze_pages([ParsedPage(2, "Example purchase 12.50")])
    assert caught.value.detail == "Transaction extraction failed on page 2: Ollama is down."
