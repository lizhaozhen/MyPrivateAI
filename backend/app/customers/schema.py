from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.database import DatabaseConnection

LEGACY_CUSTOMER = "legacy-unclaimed"


def ensure_legacy_customer(connection: "DatabaseConnection") -> None:
    connection.execute("""
        INSERT INTO customers (id, kind, created_at)
        VALUES (:id, 'guest', '1970-01-01T00:00:00+00:00') ON CONFLICT (id) DO NOTHING
    """, {"id": LEGACY_CUSTOMER})
