"""Apply numbered schema migrations once each and record them in schema_migrations.

To change the schema, add ``vNNNN_<name>.py`` with an ``upgrade(connection)``
function and append it to ``MIGRATIONS``. Never edit a migration that has been
released: databases that already ran it will not run it again.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from app.core.migrations import v0001_baseline, v0002_manual_expenses, v0003_assistant_actions, v0004_net_worth

if TYPE_CHECKING:
    from app.core.database import DatabaseConnection

Migration = tuple[int, str, Callable[["DatabaseConnection"], None]]

MIGRATIONS: list[Migration] = [
    (1, "baseline", v0001_baseline.upgrade),
    (2, "manual_expenses", v0002_manual_expenses.upgrade),
    (3, "assistant_actions", v0003_assistant_actions.upgrade),
    (4, "net_worth", v0004_net_worth.upgrade),
]

logger = logging.getLogger("myprivateai.database")


def _ensure_version_table(connection: DatabaseConnection) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY NOT NULL,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
    """)


def current_version(connection: DatabaseConnection) -> int:
    row = connection.execute("SELECT MAX(version) AS version FROM schema_migrations").fetchone()
    return row["version"] or 0


def apply_migrations(connection: DatabaseConnection, migrations: list[Migration] | None = None) -> list[int]:
    """Run pending migrations inside the caller's transaction and return their versions."""
    from app.core.database import DatabaseError

    migrations = MIGRATIONS if migrations is None else migrations
    latest = migrations[-1][0]
    _ensure_version_table(connection)
    current = current_version(connection)
    if current > latest:
        raise DatabaseError(
            f"The database schema is at version {current}, but this release only knows version {latest}. "
            "Run a newer release of the application."
        )
    applied = []
    for version, name, upgrade in migrations:
        if version <= current:
            continue
        upgrade(connection)
        connection.execute(
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (:version, :name, :now)",
            {"version": version, "name": name, "now": datetime.now(timezone.utc).isoformat()},
        )
        logger.info("schema_migration_applied", extra={
            "event": "database.migration_applied", "schema_version": version, "migration": name,
        })
        applied.append(version)
    return applied
