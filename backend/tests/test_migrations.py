import sqlite3

import pytest

from app.core import database as db_module
from app.core.database import DatabaseError
from app.core.migrations import MIGRATIONS, apply_migrations, current_version
from app.customers.schema import LEGACY_CUSTOMER


@pytest.fixture
def sqlite_path(tmp_path, monkeypatch):
    path = tmp_path / "migrations.sqlite3"
    monkeypatch.setattr(db_module, "DATABASE_PATH", path)
    return path


ALL = [version for version, _name, _upgrade in MIGRATIONS]
NEXT = len(MIGRATIONS) + 1


def migrate(migrations=None):
    with db_module._transaction(write=True, schema_change=True) as connection:
        return apply_migrations(connection, migrations)


def tables(path):
    with sqlite3.connect(path) as connection:
        return {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


def test_fresh_database_runs_every_migration_once(sqlite_path):
    assert migrate() == ALL
    assert migrate() == []
    assert {"customers", "documents", "document_chunks", "credit_card_statements",
            "billing_categories", "manual_expenses", "schema_migrations"} <= tables(sqlite_path)
    with sqlite3.connect(sqlite_path) as connection:
        applied = connection.execute("SELECT version, name FROM schema_migrations ORDER BY version").fetchall()
    assert applied == [(version, name) for version, name, _upgrade in MIGRATIONS]


def test_database_from_before_versioning_is_upgraded(sqlite_path):
    with sqlite3.connect(sqlite_path) as connection:
        connection.execute("CREATE TABLE documents (id TEXT PRIMARY KEY, filename TEXT NOT NULL, "
                           "size_bytes INTEGER NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL)")
        connection.execute("INSERT INTO documents VALUES ('old', 'old.pdf', 10, 'parsed', '2026-01-01')")
    assert migrate() == ALL
    with sqlite3.connect(sqlite_path) as connection:
        row = connection.execute("SELECT customer_id, document_type FROM documents WHERE id = 'old'").fetchone()
    assert row == (LEGACY_CUSTOMER, None)


def test_newer_database_is_refused(sqlite_path):
    migrate()
    with sqlite3.connect(sqlite_path) as connection:
        connection.execute("INSERT INTO schema_migrations VALUES (99, 'future', '2030-01-01')")
    with pytest.raises(DatabaseError, match="version 99"):
        migrate()


def test_new_migrations_run_in_order_once(sqlite_path):
    calls = []

    def add_notes(connection):
        calls.append(NEXT)
        connection.execute("CREATE TABLE notes (id TEXT PRIMARY KEY)")

    migrate()
    migrations = [*MIGRATIONS, (NEXT, "notes", add_notes)]
    assert migrate(migrations) == [NEXT]
    assert migrate(migrations) == []
    assert calls == [NEXT]
    assert "notes" in tables(sqlite_path)


def test_failed_migration_rolls_back(sqlite_path):
    def broken(connection):
        connection.execute("CREATE TABLE half_done (id TEXT)")
        connection.execute("INSERT INTO missing_table VALUES (1)")

    migrate()
    with pytest.raises(DatabaseError):
        migrate([*MIGRATIONS, (NEXT, "broken", broken)])
    assert "half_done" not in tables(sqlite_path)
    with db_module._transaction() as connection:
        assert current_version(connection) == ALL[-1]


def test_migration_versions_are_consecutive():
    assert [version for version, _name, _upgrade in MIGRATIONS] == list(range(1, len(MIGRATIONS) + 1))
