"""Manual expenses: spending that does not appear on a credit card statement."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.database import DatabaseConnection


def upgrade(connection: DatabaseConnection) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS manual_expenses (
            id TEXT PRIMARY KEY NOT NULL,
            customer_id TEXT NOT NULL REFERENCES customers(id),
            name TEXT NOT NULL,
            amount_cents BIGINT NOT NULL,
            currency TEXT NOT NULL,
            category TEXT NOT NULL,
            frequency TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT,
            created_at TEXT NOT NULL
        )
    """)
    connection.execute("CREATE INDEX IF NOT EXISTS manual_expenses_customer ON manual_expenses (customer_id)")
