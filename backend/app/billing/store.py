from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import HTTPException

from app.billing.schemas import AnalysisDraft, SavedStatement
from app.documents import service
from app.documents.schemas import DocumentResponse


def _directory() -> Path:
    return service.DATA_DIR / "finance" / "statements"


def save_statement(document: DocumentResponse, analysis: AnalysisDraft) -> None:
    statement = SavedStatement(
        document_id=document.id, filename=document.filename, analysis=analysis,
    )
    directory = _directory()
    with service._database() as connection:
        connection.execute("BEGIN IMMEDIATE")
        if connection.execute("SELECT 1 FROM documents WHERE id = ?", (document.id,)).fetchone() is None:
            raise HTTPException(404, "Document not found.")
        directory.mkdir(parents=True, exist_ok=True)
        _write_statement(directory, statement)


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
        ids = [row["id"] for row in connection.execute(
            "SELECT id FROM documents WHERE document_type = 'credit_card_statement' ORDER BY created_at DESC"
        )]
    statements = []
    for document_id in ids:
        path = _directory() / (document_id + ".json")
        try:
            statements.append(SavedStatement.model_validate_json(path.read_bytes()))
        except FileNotFoundError:
            continue
    return statements


def remove_statement(document_id: str) -> None:
    (_directory() / (document_id + ".json")).unlink(missing_ok=True)
