from pathlib import Path

from fastapi import HTTPException

from app.documents import service
from app.documents.schemas import DocumentType


def get_saved_pdf(document_id: str) -> tuple[dict[str, object], Path]:
    with service._database() as connection:
        row = connection.execute(
            "SELECT * FROM documents WHERE id = ?", (document_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return service._row_to_dict(row), service.DOCUMENTS_DIR / (row["id"] + ".pdf")


def set_document_type(document_id: str, document_type: DocumentType) -> None:
    with service._database() as connection:
        result = connection.execute(
            "UPDATE documents SET document_type = ? WHERE id = ?", (document_type, document_id)
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Document not found.")
