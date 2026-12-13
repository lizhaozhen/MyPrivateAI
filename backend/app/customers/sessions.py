from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from uuid import uuid4

from fastapi import Request, Response

from app.core.database import DatabaseConnection, database, for_update
from app.core.errors import AuthenticationRequiredError
from app.customers.config import SECURE_COOKIES

COOKIE_NAME = "__Host-myprivateai_session" if SECURE_COOKIES else "myprivateai_session"
GUEST_LIFETIME = timedelta(days=365)
LOGIN_LIFETIME = timedelta(days=30)
PENDING_LIFETIME = timedelta(minutes=15)


@dataclass(frozen=True)
class CustomerSession:
    token_hash: str
    customer_id: str | None
    kind: str | None


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _token_hash(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def _read_session(connection: DatabaseConnection, token_hash: str, *, lock: bool = False) -> CustomerSession | None:
    query = """SELECT customer_id FROM customer_sessions
               WHERE token_hash = :token AND revoked_at IS NULL AND expires_at > :now"""
    if lock:
        query = for_update(connection, query)
    row = connection.execute(query, {"token": token_hash, "now": _now().isoformat()}).fetchone()
    if row is None:
        return None
    customer_id = row["customer_id"]
    customer = connection.execute(
        "SELECT kind FROM customers WHERE id = :id", {"id": customer_id}
    ).fetchone() if customer_id else None
    return CustomerSession(token_hash, customer_id, customer["kind"] if customer else None)


def current_session(request: Request) -> CustomerSession | None:
    if hasattr(request.state, "customer_session"):
        return request.state.customer_session
    token = request.cookies.get(COOKIE_NAME)
    session = None
    if token:
        with database() as connection:
            session = _read_session(connection, _token_hash(token))
    request.state.customer_session = session
    return session


def create_session(connection: DatabaseConnection, customer_id: str | None = None) -> str:
    token = token_urlsafe(32)
    now = _now()
    lifetime = LOGIN_LIFETIME if customer_id else PENDING_LIFETIME
    connection.execute("DELETE FROM customer_sessions WHERE expires_at <= :now", {"now": now.isoformat()})
    connection.execute("""
        INSERT INTO customer_sessions (token_hash, customer_id, created_at, expires_at)
        VALUES (:token, :customer, :now, :expires)
    """, {"token": _token_hash(token), "customer": customer_id,
          "now": now.isoformat(), "expires": (now + lifetime).isoformat()})
    return token


def set_session_cookie(response: Response, token: str, lifetime: timedelta) -> None:
    response.set_cookie(
        COOKIE_NAME, token, max_age=int(lifetime.total_seconds()), path="/",
        httponly=True, secure=SECURE_COOKIES, samesite="lax",
    )


def start_upload_session(request: Request, response: Response) -> CustomerSession:
    session = current_session(request)
    if session:
        return session
    with database(write=True) as connection:
        token = create_session(connection)
    set_session_cookie(response, token, GUEST_LIFETIME)
    return CustomerSession(_token_hash(token), None, None)


def create_customer(connection: DatabaseConnection, kind: str) -> str:
    customer_id = uuid4().hex
    now = _now().isoformat()
    connection.execute("""
        INSERT INTO customers (id, kind, created_at, registered_at) VALUES (:id, :kind, :now, :registered)
    """, {"id": customer_id, "kind": kind, "now": now, "registered": now if kind == "registered" else None})
    return customer_id


def customer_for_upload(connection: DatabaseConnection, session: CustomerSession) -> str:
    current = _read_session(connection, session.token_hash, lock=True)
    if current is None:
        raise AuthenticationRequiredError("Your upload session expired. Try again.")
    if current.customer_id:
        return current.customer_id
    customer_id = create_customer(connection, "guest")
    connection.execute("""
        UPDATE customer_sessions SET customer_id = :customer, expires_at = :expires WHERE token_hash = :token
    """, {"customer": customer_id, "expires": (_now() + GUEST_LIFETIME).isoformat(), "token": session.token_hash})
    return customer_id


def revoke_session(connection: DatabaseConnection, token_hash: str) -> None:
    connection.execute("""
        UPDATE customer_sessions SET revoked_at = :now WHERE token_hash = :token AND revoked_at IS NULL
    """, {"now": _now().isoformat(), "token": token_hash})
