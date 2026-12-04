import sqlite3
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import HTTPException

from app.billing.category_rules import apply_category_settings
from app.billing.category_settings import CategorySettings, read_settings
from app.billing.schemas import (
    AnalysisDraft, SavedStatement, TransactionCategoryUpdate, TransactionIdentity,
)
from app.billing.statement_repository import ensure_tables, read_statement, write_statement
from app.billing.transaction_categories import categorize_saved_transactions
from app.documents import service
from app.documents.schemas import DocumentResponse


@contextmanager
def _statement_database() -> Iterator[sqlite3.Connection]:
    with service._database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        ensure_tables(connection)
        yield connection


def save_statement(document: DocumentResponse, analysis: AnalysisDraft) -> AnalysisDraft:
    with _statement_database() as connection:
        if connection.execute("SELECT 1 FROM documents WHERE id = ?", (document.id,)).fetchone() is None:
            raise HTTPException(404, "Document not found.")
        previous = read_statement(connection, document.id)
        statement = SavedStatement(
            document_id=document.id, filename=document.filename,
            analysis=_preserve_overrides(analysis, previous),
        )
        settings = read_settings(connection)
        write_statement(connection, statement)
    return _with_categories(statement, settings).analysis


def list_statements() -> list[SavedStatement]:
    with service._database() as connection:
        ensure_tables(connection)
        connection.execute("BEGIN")
        settings = read_settings(connection)
        documents = connection.execute(
            """SELECT d.id FROM documents d JOIN credit_card_statements s ON s.document_id = d.id
               WHERE d.document_type = 'credit_card_statement' ORDER BY d.created_at DESC"""
        ).fetchall()
        statements = [read_statement(connection, row["id"]) for row in documents]
    return [_with_categories(statement, settings) for statement in statements if statement is not None]


def _with_categories(statement: SavedStatement, settings: CategorySettings) -> SavedStatement:
    normalized = categorize_saved_transactions(statement.analysis, settings.categories)
    return statement.model_copy(update={"analysis": apply_category_settings(normalized, settings)})


def _preserve_overrides(analysis: AnalysisDraft, previous: SavedStatement | None) -> AnalysisDraft:
    if previous is None:
        return analysis
    old_rows = previous.analysis.transactions
    old_keys = [TransactionIdentity.from_row(row).key() for row in old_rows]
    old_counts = Counter(old_keys)
    overrides = {
        key: row for key, row in zip(old_keys, old_rows)
        if row.category_overridden and old_counts[key] == 1
    }
    if not overrides:
        return analysis
    new_keys = [TransactionIdentity.from_row(row).key() for row in analysis.transactions]
    new_counts = Counter(new_keys)
    rows = [
        row.model_copy(update={"category": overrides[key].category, "category_overridden": True,
                               "category_override_revision": overrides[key].category_override_revision})
        if key in overrides and new_counts[key] == 1 else row
        for key, row in zip(new_keys, analysis.transactions)
    ]
    return analysis.model_copy(update={"transactions": rows})


def update_category(
    document_id: str, index: int, update: TransactionCategoryUpdate,
) -> SavedStatement:
    with _statement_database() as connection:
        settings = read_settings(connection)
        if update.category not in settings.categories:
            raise HTTPException(422, "Choose a valid transaction category.")
        row = connection.execute(
            "SELECT id FROM documents WHERE id = ? AND document_type = 'credit_card_statement'",
            (document_id,),
        ).fetchone()
        statement = read_statement(connection, row["id"]) if row is not None else None
        if statement is None:
            raise HTTPException(404, "Saved statement not found.")
        rows = statement.analysis.transactions
        if not 0 <= index < len(rows) or TransactionIdentity.from_row(rows[index]) != update.transaction:
            raise HTTPException(409, "The statement changed. Reopen Bills before editing this transaction.")
        if rows[index].kind not in {"purchase", "refund"}:
            raise HTTPException(422, "Only purchases and refunds have spending categories.")
        rows[index] = rows[index].model_copy(update={"category": update.category, "category_overridden": True,
                                                         "category_override_revision": settings.revision})
        connection.execute(
            """UPDATE credit_card_transactions
               SET category = ?, category_overridden = 1, category_override_revision = ?
               WHERE document_id = ? AND row_index = ?""",
            (update.category, settings.revision, document_id, index),
        )
    return _with_categories(statement, settings)


def remove_legacy_statement(document_id: str) -> None:
    (service.DATA_DIR / "finance" / "statements" / f"{document_id}.json").unlink(missing_ok=True)
