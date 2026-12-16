import pytest
from fastapi.testclient import TestClient

from app.core import database as db_module
from app.core import request_limits
from app.customers.sessions import create_session
from app.main import app


@pytest.fixture
def limited_api(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    monkeypatch.setattr(request_limits, "monotonic", lambda: 125.0)
    with TestClient(app, follow_redirects=False) as client:
        yield client


def test_upload_limit_runs_before_body_and_ignores_forwarding_headers(limited_api, monkeypatch):
    monkeypatch.setitem(request_limits.POLICIES, "upload", request_limits.Policy(1))
    assert limited_api.post("/api/documents", headers={"X-Forwarded-For": "192.0.2.1"}).status_code == 422

    def unread_body():
        pytest.fail("A rate-limited request must not read its body.")
        yield b""

    origin = "http://localhost:5173"
    result = limited_api.post(
        "/api/documents/analyze", content=unread_body(),
        headers={"X-Forwarded-For": "192.0.2.2", "Origin": origin},
    )
    assert result.status_code == 429
    assert result.headers["Retry-After"] == "55"
    assert result.headers["Cache-Control"] == "no-store"
    assert result.headers["Access-Control-Allow-Origin"] == origin
    assert result.headers["Access-Control-Expose-Headers"] == "Retry-After"

    monkeypatch.setattr(request_limits, "monotonic", lambda: 180.0)
    assert limited_api.post("/api/documents").status_code == 422


def test_processing_limit_follows_customer_across_sessions(limited_api, new_customer, monkeypatch):
    monkeypatch.setitem(request_limits.POLICIES, "processing", request_limits.Policy(4, per_customer=1))
    owner, cookies = new_customer()
    _, other_cookies = new_customer()
    with db_module.database(write=True) as connection:
        rotated_token = create_session(connection, owner)
    cookie_name, original_token = next(iter(cookies.items()))
    other_token = other_cookies[cookie_name]

    def index(token):
        return limited_api.post("/api/documents/missing/index", headers={"Cookie": f"{cookie_name}={token}"})

    assert index(original_token).status_code == 404
    assert index(rotated_token).status_code == 429
    assert index(other_token).status_code == 404


def test_concurrent_upload_and_analysis_reservations_release_all_slots(monkeypatch):
    monkeypatch.setitem(request_limits.POLICIES, "processing", request_limits.Policy(10, concurrent=1))
    monkeypatch.setitem(request_limits.POLICIES, "upload", request_limits.Policy(10, concurrent=1))
    limits = request_limits.RequestLimits()
    assert limits.reserve(("processing",)) is None
    assert limits.reserve(("upload", "processing")) == ("processing", 1)
    assert limits.reserve(("upload",)) is None
    limits.release(("processing",))
    limits.release(("upload",))
    assert limits.reserve(("upload", "processing")) is None
    limits.release(("upload", "processing"))


def test_guest_limit_and_health_probes_use_separate_budgets(limited_api, monkeypatch):
    monkeypatch.setitem(request_limits.POLICIES, "auth", request_limits.Policy(1))
    monkeypatch.setitem(request_limits.POLICIES, "general", request_limits.Policy(1))
    assert limited_api.post("/api/auth/guest").status_code == 200
    assert limited_api.get("/api/auth/callback").status_code == 429
    assert limited_api.get("/api/me").status_code == 200
    assert limited_api.get("/api/me").status_code == 429
    assert limited_api.get("/api/health").status_code == 200


def test_assistant_messages_use_processing_budget(limited_api, monkeypatch):
    monkeypatch.setitem(request_limits.POLICIES, "processing", request_limits.Policy(1))
    monkeypatch.setitem(request_limits.POLICIES, "general", request_limits.Policy(1))
    assert limited_api.post("/api/assistant/messages", json={"messages": []}).status_code == 422
    result = limited_api.post("/api/assistant/messages", json={"messages": []})
    assert result.status_code == 429
    assert result.headers["Retry-After"] == "55"
    assert limited_api.get("/api/me").status_code == 200
