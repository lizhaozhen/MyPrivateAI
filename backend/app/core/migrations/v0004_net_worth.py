"""Assets and liabilities: accounts the household owns or owes, each with dated balances."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.database import DatabaseConnection


def upgrade(connection: DatabaseConnection) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS net_worth_accounts (
            id TEXT PRIMARY KEY NOT NULL,
            customer_id TEXT NOT NULL REFERENCES customers(id),
            name TEXT NOT NULL,
            side TEXT NOT NULL,
            kind TEXT NOT NULL,
            currency TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    connection.execute("CREATE INDEX IF NOT EXISTS net_worth_accounts_customer ON net_worth_accounts (customer_id)")
    connection.execute("""
        CREATE TABLE IF NOT EXISTS account_balances (
            account_id TEXT NOT NULL REFERENCES net_worth_accounts(id),
            as_of TEXT NOT NULL,
            amount_cents BIGINT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (account_id, as_of)
        )
    """)
