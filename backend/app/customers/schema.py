from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.database import DatabaseConnection

LEGACY_CUSTOMER = "legacy-unclaimed"


def ensure_customer_tables(connection: "DatabaseConnection") -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id TEXT PRIMARY KEY NOT NULL,
            kind TEXT NOT NULL CHECK (kind IN ('guest', 'registered')),
            created_at TEXT NOT NULL,
            registered_at TEXT,
            CHECK ((kind = 'guest' AND registered_at IS NULL)
                OR (kind = 'registered' AND registered_at IS NOT NULL))
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS customer_oidc_identities (
            issuer TEXT NOT NULL,
            subject TEXT NOT NULL,
            customer_id TEXT NOT NULL UNIQUE REFERENCES customers(id),
            PRIMARY KEY (issuer, subject)
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS customer_sessions (
            token_hash TEXT PRIMARY KEY NOT NULL,
            customer_id TEXT REFERENCES customers(id),
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            revoked_at TEXT
        )
    """)
    connection.execute("CREATE INDEX IF NOT EXISTS customer_sessions_customer ON customer_sessions (customer_id)")
    connection.execute("CREATE INDEX IF NOT EXISTS customer_sessions_expires ON customer_sessions (expires_at)")


def ensure_legacy_customer(connection: "DatabaseConnection") -> None:
    connection.execute("""
        INSERT INTO customers (id, kind, created_at)
        VALUES (:id, 'guest', '1970-01-01T00:00:00+00:00') ON CONFLICT (id) DO NOTHING
    """, {"id": LEGACY_CUSTOMER})
