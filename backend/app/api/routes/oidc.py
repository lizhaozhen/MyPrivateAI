from functools import lru_cache

from fastapi import APIRouter, HTTPException, Request
from starlette.responses import RedirectResponse

from app.customers import config
from app.customers.dependencies import OptionalSession
from app.customers.identity import IdentityAlreadyLinked, LoginSessionChanged, complete_login
from app.customers.sessions import LOGIN_LIFETIME, set_session_cookie

router = APIRouter(prefix="/auth", tags=["customers"])
CALLBACK_PATH = "/api/auth/callback"


@lru_cache(maxsize=1)
def _client():
    from authlib.integrations.starlette_client import OAuth

    oauth = OAuth()
    return oauth.register(
        name="identity_provider",
        client_id=config.OIDC_CLIENT_ID,
        client_secret=config.OIDC_CLIENT_SECRET,
        server_metadata_url=config.OIDC_DISCOVERY_URL,
        client_kwargs={"scope": "openid", "code_challenge_method": "S256"},
    )


def _provider_errors() -> tuple[type[Exception], ...]:
    from authlib.common.errors import AuthlibBaseError
    from httpx2 import HTTPError
    from joserfc.errors import JoseError

    return AuthlibBaseError, HTTPError, JoseError, KeyError, ValueError


@router.post("/login")
async def login(request: Request, session: OptionalSession) -> RedirectResponse:
    if not config.oidc_enabled():
        raise HTTPException(404, "OIDC is unavailable.")
    request.session.clear()
    request.session["previous_session"] = session.token_hash if session else None
    try:
        return await _client().authorize_redirect(request, config.PUBLIC_ORIGIN + CALLBACK_PATH)
    except _provider_errors():
        request.session.clear()
        return RedirectResponse("/?auth=unavailable", status_code=303)


@router.get("/callback")
async def callback(request: Request, session: OptionalSession) -> RedirectResponse:
    if not config.oidc_enabled():
        raise HTTPException(404, "OIDC is unavailable.")
    from authlib.oidc.core import UserInfo
    from starlette.concurrency import run_in_threadpool

    try:
        previous_hash = request.session["previous_session"]
        if previous_hash != (session.token_hash if session else None):
            raise LoginSessionChanged
        client = _client()
        result = await client.authorize_access_token(request)
        claims = result["userinfo"]
        if not isinstance(claims, UserInfo):
            raise ValueError("Missing verified ID token claims.")
        issuer, subject = claims["iss"], claims["sub"]
        metadata = await client.load_server_metadata()
        if not issuer or issuer != metadata.get("issuer") or not isinstance(subject, str) or not subject:
            raise ValueError("Invalid OIDC identity.")
        token = await run_in_threadpool(complete_login, issuer, subject, previous_hash)
    except IdentityAlreadyLinked:
        return RedirectResponse("/?auth=already-linked", status_code=303)
    except (*_provider_errors(), LoginSessionChanged):
        return RedirectResponse("/?auth=failed", status_code=303)
    finally:
        request.session.clear()
    response = RedirectResponse("/", status_code=303)
    set_session_cookie(response, token, LOGIN_LIFETIME)
    return response
