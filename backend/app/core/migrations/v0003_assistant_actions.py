"""Assistant actions: changes the assistant proposed, kept until the user confirms or cancels them."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.database import DatabaseConnection


def upgrade(connection: DatabaseConnection) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS assistant_actions (
            id TEXT PRIMARY KEY NOT NULL,
            customer_id TEXT NOT NULL REFERENCES customers(id),
            tool TEXT NOT NULL,
            arguments TEXT NOT NULL,
            status TEXT NOT NULL,
            result TEXT,
            created_at TEXT NOT NULL
        )
    """)
    connection.execute("CREATE INDEX IF NOT EXISTS assistant_actions_customer ON assistant_actions (customer_id)")
