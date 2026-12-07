import base64
import hashlib
import time
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
from fastapi.testclient import TestClient

from app.api.routes import customers, oidc
from app.core import database as db_module

ISSUER = "https://identity.example"
CLIENT_ID = "integration-test"


@pytest.fixture
def oidc_client(tmp_path, monkeypatch):
    pytest.importorskip("authlib")
    pytest.importorskip("itsdangerous")
    from fastapi import FastAPI
    from starlette.middleware.sessions import SessionMiddleware

    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    monkeypatch.setattr(oidc.config, "PUBLIC_ORIGIN", "http://testserver")
    monkeypatch.setattr(oidc.config, "OIDC_DISCOVERY_URL", f"{ISSUER}/.well-known/openid-configuration")
    monkeypatch.setattr(oidc.config, "OIDC_CLIENT_ID", CLIENT_ID)
    monkeypatch.setattr(oidc.config, "OIDC_CLIENT_SECRET", "integration-test-placeholder")
    monkeypatch.setattr(oidc.config, "OIDC_STATE_SECRET", "integration-test-state-placeholder")
    oidc._client.cache_clear()
    provider = _Provider()
    oidc._client().client_kwargs["transport"] = provider.transport
    api = FastAPI()
    api.add_middleware(SessionMiddleware, secret_key=oidc.config.OIDC_STATE_SECRET, path="/api/auth")
    api.include_router(customers.router, prefix="/api")
    api.include_router(oidc.router, prefix="/api")
    try:
        with TestClient(api, follow_redirects=False) as client:
            yield client, provider
    finally:
        oidc._client.cache_clear()


class _Provider:
    def __init__(self):
        import httpx2
        from joserfc.jwk import RSAKey

        self.key = RSAKey.generate_key(2048, {"kid": "test-key"})
        self.transport = httpx2.MockTransport(self.request)
        self.login_parameters = {}

    def request(self, request):
        import httpx2

        if request.url.path == "/.well-known/openid-configuration":
            return httpx2.Response(200, json={
                "issuer": ISSUER, "authorization_endpoint": f"{ISSUER}/authorize",
                "token_endpoint": f"{ISSUER}/token", "jwks_uri": f"{ISSUER}/jwks",
                "id_token_signing_alg_values_supported": ["RS256"],
                "code_challenge_methods_supported": ["S256"],
            })
        if request.url.path == "/jwks":
            return httpx2.Response(200, json={"keys": [self.key.as_dict(private=False)]})
        assert request.url.path == "/token"
        return httpx2.Response(200, json=self._exchange(request))

    def _exchange(self, request):
        from joserfc import jwt

        body = parse_qs(request.content.decode())
        assert body["code"] == ["provider-test-code"]
        digest = hashlib.sha256(body["code_verifier"][0].encode()).digest()
        assert base64.urlsafe_b64encode(digest).rstrip(b"=").decode() == self.login_parameters["code_challenge"][0]
        now = int(time.time())
        token = jwt.encode({"alg": "RS256", "kid": "test-key"}, {
            "iss": ISSUER, "sub": "test-person", "aud": CLIENT_ID,
            "nonce": self.login_parameters["nonce"][0], "iat": now, "exp": now + 600,
        }, self.key)
        return {"token_type": "Bearer", "access_token": "integration-test-token", "id_token": token}


def _login(client, provider, *, valid_state=True):
    redirect = client.post("/api/auth/login")
    assert redirect.status_code == 302
    provider.login_parameters = parse_qs(urlsplit(redirect.headers["location"]).query)
    assert provider.login_parameters["redirect_uri"] == ["http://testserver/api/auth/callback"]
    assert provider.login_parameters["code_challenge_method"] == ["S256"]
    state = provider.login_parameters["state"][0] if valid_state else "invalid-state"
    query = urlencode({"code": "provider-test-code", "state": state})
    return client.get("/api/auth/callback?" + query)


def test_open_oidc_registration_and_sign_in(oidc_client):
    client, provider = oidc_client
    assert _login(client, provider, valid_state=False).headers["location"] == "/?auth=failed"
    assert client.get("/api/me").json()["customer_id"] is None
    assert _login(client, provider).headers["location"] == "/"
    owner = client.get("/api/me").json()
    assert owner["kind"] == "registered"
    assert owner["customer_id"]
    assert client.post("/api/auth/logout").status_code == 303
    assert client.get("/api/me").json()["customer_id"] is None
    assert _login(client, provider).headers["location"] == "/"
    assert client.get("/api/me").json()["customer_id"] == owner["customer_id"]
