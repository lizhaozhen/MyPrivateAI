from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import HTTPException

from app.billing.category_rules import apply_category_settings
from app.billing.category_settings import CategorySettings, read_settings
from app.billing.schemas import (
    AnalysisDraft, SavedStatement, TransactionCategoryUpdate, TransactionIdentity,
)
from app.billing.transaction_categories import categorize_saved_transactions
from app.documents import service
from app.documents.schemas import DocumentResponse


def _directory() -> Path:
    return service.DATA_DIR / "finance" / "statements"


def save_statement(document: DocumentResponse, analysis: AnalysisDraft) -> AnalysisDraft:
    statement = SavedStatement(
        document_id=document.id, filename=document.filename, analysis=analysis,
    )
    directory = _directory()
    with service._database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        if connection.execute("SELECT 1 FROM documents WHERE id = ?", (document.id,)).fetchone() is None:
            raise HTTPException(404, "Document not found.")
        directory.mkdir(parents=True, exist_ok=True)
        statement.analysis = _preserve_overrides(analysis, _read_statement(document.id))
        settings = read_settings(connection)
        _write_statement(directory, statement)
    return _with_categories(statement, settings).analysis


def _write_statement(directory: Path, statement: SavedStatement) -> None:
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as output:
        pending = Path(output.name)
    try:
        pending.write_text(statement.model_dump_json(indent=2), encoding="utf-8")
        pending.replace(directory / (statement.document_id + ".json"))
    finally:
        pending.unlink(missing_ok=True)


def list_statements() -> list[SavedStatement]:
    with service._database() as connection:
        settings = read_settings(connection)
        ids = [row["id"] for row in connection.execute(
            "SELECT id FROM documents WHERE document_type = 'credit_card_statement' ORDER BY created_at DESC"
        )]
    statements = []
    for document_id in ids:
        statement = _read_statement(document_id)
        if statement is not None:
            statements.append(_with_categories(statement, settings))
    return statements


def _read_statement(document_id: str) -> SavedStatement | None:
    path = _directory() / (document_id + ".json")
    try:
        return SavedStatement.model_validate_json(path.read_bytes())
    except FileNotFoundError:
        return None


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
    with service._database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        settings = read_settings(connection)
        if update.category not in settings.categories:
            raise HTTPException(422, "Choose a valid transaction category.")
        row = connection.execute(
            "SELECT id FROM documents WHERE id = ? AND document_type = 'credit_card_statement'",
            (document_id,),
        ).fetchone()
        statement = _read_statement(row["id"]) if row is not None else None
        if statement is None:
            raise HTTPException(404, "Saved statement not found.")
        rows = statement.analysis.transactions
        if not 0 <= index < len(rows) or TransactionIdentity.from_row(rows[index]) != update.transaction:
            raise HTTPException(409, "The statement changed. Reopen Bills before editing this transaction.")
        if rows[index].kind not in {"purchase", "refund"}:
            raise HTTPException(422, "Only purchases and refunds have spending categories.")
        rows[index] = rows[index].model_copy(update={"category": update.category, "category_overridden": True,
                                                         "category_override_revision": settings.revision})
        _write_statement(_directory(), statement)
    return _with_categories(statement, settings)


def remove_statement(document_id: str) -> None:
    (_directory() / (document_id + ".json")).unlink(missing_ok=True)
