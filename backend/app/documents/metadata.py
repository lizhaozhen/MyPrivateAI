from fastapi import HTTPException

from app.core.database import database
from app.documents.schemas import DocumentType


def get_document(customer_id: str, document_id: str) -> dict[str, object]:
    with database() as connection:
        row = connection.execute(
            "SELECT * FROM documents WHERE id = :id AND customer_id = :owner", {"id": document_id, "owner": customer_id},
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return dict(row)


def set_document_type(customer_id: str, document_id: str, document_type: DocumentType) -> None:
    with database(write=True) as connection:
        result = connection.execute(
            "UPDATE documents SET document_type = :kind WHERE id = :id AND customer_id = :owner",
            {"kind": document_type, "id": document_id, "owner": customer_id},
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Document not found.")
