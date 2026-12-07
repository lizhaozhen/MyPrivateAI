from fastapi import APIRouter, Response
from starlette.responses import RedirectResponse

from app.core.database import database
from app.customers import config
from app.customers.dependencies import OptionalSession, UploadSession
from app.customers.sessions import COOKIE_NAME, revoke_session

router = APIRouter(tags=["customers"])
GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"


@router.get("/me")
def me(session: OptionalSession) -> dict:
    oidc_enabled = config.oidc_enabled()
    uses_google = oidc_enabled and config.OIDC_DISCOVERY_URL == GOOGLE_DISCOVERY_URL
    return {
        "customer_id": session.customer_id if session else None,
        "kind": session.kind if session else None,
        "oidc_enabled": oidc_enabled,
        "oidc_provider": "google" if uses_google else None,
        "hosted": config.HOSTED,
    }


@router.post("/auth/guest")
def prepare_guest(_: UploadSession) -> dict:
    return {"status": "ready"}


@router.post("/auth/logout")
def logout(session: OptionalSession) -> Response:
    if session:
        with database(write=True) as connection:
            revoke_session(connection, session.token_hash)
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie(COOKIE_NAME, secure=config.SECURE_COOKIES, httponly=True, samesite="lax")
    return response
