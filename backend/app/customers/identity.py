from app.core.database import database
from app.customers.sessions import (
    _now,
    _read_session,
    create_customer,
    create_session,
    revoke_session,
)


class IdentityAlreadyLinked(Exception):
    pass


class LoginSessionChanged(Exception):
    pass


def _find_customer(connection, issuer: str, subject: str) -> str | None:
    row = connection.execute("""
        SELECT customer_id FROM customer_oidc_identities WHERE issuer = :issuer AND subject = :subject
    """, {"issuer": issuer, "subject": subject}).fetchone()
    return row["customer_id"] if row else None


def complete_login(issuer: str, subject: str, previous_hash: str | None) -> str:
    with database(write=True) as connection:
        if connection.postgres:
            connection.execute("SELECT pg_advisory_xact_lock(784568525)")
        previous = _read_session(connection, previous_hash, lock=True) if previous_hash else None
        if previous_hash and previous is None:
            raise LoginSessionChanged
        customer_id = _find_customer(connection, issuer, subject)
        guest_id = previous.customer_id if previous and previous.kind == "guest" else None
        if customer_id and guest_id and customer_id != guest_id:
            raise IdentityAlreadyLinked
        if customer_id is None:
            customer_id = guest_id or create_customer(connection, "registered")
            connection.execute("""
                INSERT INTO customer_oidc_identities (issuer, subject, customer_id)
                VALUES (:issuer, :subject, :id)
            """, {"issuer": issuer, "subject": subject, "id": customer_id})
            if guest_id:
                connection.execute("""
                    UPDATE customers SET kind = 'registered', registered_at = :now WHERE id = :id
                """, {"now": _now().isoformat(), "id": guest_id})
        if previous_hash:
            revoke_session(connection, previous_hash)
        return create_session(connection, customer_id)
