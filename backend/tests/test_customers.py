from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import database as db_module
from app.customers import config
from app.customers.identity import IdentityAlreadyLinked, complete_login
from app.customers.sessions import COOKIE_NAME, current_session
from app.documents import service
from app.main import app
from app.retrieval import chroma_vectors, vector_store

PDF = Path(__file__).parent / "fixtures" / "example.pdf"


@pytest.fixture
def customers(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    monkeypatch.setattr(service, "DOCUMENTS_DIR", tmp_path / "documents")
    monkeypatch.setattr(chroma_vectors, "VECTOR_DIR", tmp_path / "vectors")
    monkeypatch.setattr(vector_store, "create_embeddings", lambda texts: [[1.0, 0.0] for _ in texts])
    with TestClient(app) as alice, TestClient(app) as bob:
        yield alice, bob


def _upload(client, filename):
    response = client.post("/api/documents", files={"file": (filename, PDF.read_bytes(), "application/pdf")})
    assert response.status_code == 201
    return response.json()["id"]


def _customer_count():
    with db_module.database() as connection:
        return connection.execute("SELECT COUNT(*) FROM customers").fetchone()[0]


@pytest.mark.parametrize(("discovery_url", "provider"), [
    ("https://accounts.google.com/.well-known/openid-configuration", "google"),
    ("https://issuer.example/.well-known/openid-configuration", None),
])
def test_me_identifies_google_for_the_sign_in_button(customers, monkeypatch, discovery_url, provider):
    alice, _ = customers
    monkeypatch.setattr(config, "oidc_enabled", lambda: True)
    monkeypatch.setattr(config, "OIDC_DISCOVERY_URL", discovery_url)
    assert alice.get("/api/me").json()["oidc_provider"] == provider


def test_guest_is_created_only_after_first_accepted_pdf(customers):
    alice, _ = customers
    assert alice.get("/api/me").json()["customer_id"] is None
    assert alice.post("/api/auth/guest").status_code == 200
    invalid = alice.post("/api/documents", files={"file": ("wrong.txt", b"hello", "text/plain")})
    assert invalid.status_code == 415
    assert _customer_count() == 0
    first = _upload(alice, "first.pdf")
    owner = alice.get("/api/me").json()
    second = _upload(alice, "second.pdf")
    assert owner["kind"] == "guest"
    assert alice.get("/api/me").json() == owner
    assert _customer_count() == 1
    assert {document["id"] for document in alice.get("/api/documents").json()} == {first, second}


def test_customers_cannot_access_another_customers_documents_or_settings(customers):
    alice, bob = customers
    a_id = _upload(alice, "alice.pdf")
    b_id = _upload(bob, "bob.pdf")
    for customer, doc_id in [(alice, a_id), (bob, b_id)]:
        assert customer.post(f"/api/documents/{doc_id}/index").status_code == 200
        assert [document["id"] for document in customer.get("/api/documents").json()] == [doc_id]
        results = customer.post("/api/search", json={"query": "annual premium"}).json()["results"]
        assert {result["metadata"]["document_id"] for result in results} == {doc_id}
    assert alice.delete(f"/api/documents/{b_id}").status_code == 404
    assert alice.post(f"/api/documents/{b_id}/analyze").status_code == 404
    assert alice.post(f"/api/documents/{b_id}/index").status_code == 404
    settings = alice.get("/api/bills/categories").json()
    categories = {**settings["categories"], "clubs": "Local clubs"}
    assert alice.put("/api/bills/categories", json={"revision": settings["revision"], "categories": categories}).status_code == 200
    assert "clubs" not in bob.get("/api/bills/categories").json()["categories"]
    response = alice.delete(f"/api/documents/{a_id}", headers={"Origin": "https://other.example"})
    assert response.status_code == 403


def _session_hash(client):
    from starlette.requests import Request

    cookie = f"{COOKIE_NAME}={client.cookies.get(COOKIE_NAME)}".encode()
    request = Request({"type": "http", "headers": [(b"cookie", cookie)]})
    return current_session(request).token_hash


def test_oidc_identity_upgrade_preserves_library_and_rotates_session(customers):
    alice, bob = customers
    document_id = _upload(alice, "guest.pdf")
    owner = alice.get("/api/me").json()["customer_id"]
    token = complete_login("https://issuer.example", "alice", _session_hash(alice))
    assert alice.get("/api/documents").json() == []
    alice.cookies.set(COOKIE_NAME, token, domain="testserver.local")
    assert alice.get("/api/me").json()["kind"] == "registered"
    assert alice.get("/api/me").json()["customer_id"] == owner
    assert alice.get("/api/documents").json()[0]["id"] == document_id
    assert alice.post("/api/auth/logout", follow_redirects=False).status_code == 303

    _upload(bob, "other-guest.pdf")
    with pytest.raises(IdentityAlreadyLinked):
        complete_login("https://issuer.example", "alice", _session_hash(bob))
    assert bob.get("/api/me").json()["kind"] == "guest"
    token = complete_login("https://issuer.example", "alice", None)
    alice.cookies.set(COOKIE_NAME, token, domain="testserver.local")
    assert alice.get("/api/me").json()["customer_id"] == owner
