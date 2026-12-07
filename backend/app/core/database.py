"""Open a transaction using SQLite or psycopg, with shared named SQL parameters."""

import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from app.core.config import DATABASE_PATH, DATABASE_URL
from app.core.database_schema import ensure_billing_tables, ensure_document_tables, ensure_vector_table
from app.customers.schema import ensure_customer_tables

_PARAMETERS = re.compile(r"(?<!:):([a-zA-Z_]\w*)")


class DatabaseError(RuntimeError):
    pass


class DatabaseConnection:
    def __init__(self, connection, *, postgres: bool) -> None:
        self.connection = connection
        self.postgres = postgres

    def execute(self, statement: str, parameters=None):
        if self.postgres:
            statement = _PARAMETERS.sub(r"%(\1)s", statement)
        if parameters is None:
            return self.connection.execute(statement)
        return self.connection.execute(statement, parameters)

    def executemany(self, statement: str, rows: list[dict]) -> None:
        if self.postgres:
            with self.connection.cursor() as cursor:
                cursor.executemany(_PARAMETERS.sub(r"%(\1)s", statement), rows)
        else:
            self.connection.executemany(statement, rows)


def uses_postgres() -> bool:
    return bool(DATABASE_URL)


def _connect():
    if uses_postgres():
        import psycopg
        from psycopg.rows import dict_row

        try:
            return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=5), psycopg.Error
        except psycopg.Error:
            raise DatabaseError("Could not connect to PostgreSQL.") from None

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        connection = sqlite3.connect(DATABASE_PATH)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection, sqlite3.Error
    except sqlite3.Error:
        raise DatabaseError("Could not open SQLite.") from None


@lru_cache(maxsize=16)
def _initialize(target, postgres: bool) -> None:
    with _transaction(write=True, schema_change=True) as connection:
        if postgres:
            # Multiple Azure revisions can start while sharing the same database.
            connection.execute("SELECT pg_advisory_xact_lock(784568524)")
        ensure_customer_tables(connection)
        ensure_document_tables(connection)
        if postgres:
            ensure_vector_table(connection)
        ensure_billing_tables(connection)
        if not postgres and connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise DatabaseError("A schema migration would violate a foreign key.")


@contextmanager
def _transaction(*, write: bool = False, snapshot: bool = False,
                 schema_change: bool = False) -> Iterator[DatabaseConnection]:
    raw, error_type = _connect()
    try:
        if schema_change and not uses_postgres():
            raw.execute("PRAGMA foreign_keys = OFF")
        with raw:
            if uses_postgres():
                if snapshot:
                    raw.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
            else:
                raw.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield DatabaseConnection(raw, postgres=uses_postgres())
    except error_type as error:
        raise DatabaseError("Database operation failed.") from error
    finally:
        raw.close()


@contextmanager
def database(*, write: bool = False, snapshot: bool = False) -> Iterator[DatabaseConnection]:
    _initialize(DATABASE_URL if uses_postgres() else DATABASE_PATH, uses_postgres())
    with _transaction(write=write, snapshot=snapshot) as connection:
        yield connection


def for_update(connection: DatabaseConnection, statement: str) -> str:
    return statement + " FOR UPDATE" if connection.postgres else statement
