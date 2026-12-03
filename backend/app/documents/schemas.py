from datetime import datetime
from typing import Literal

from pydantic import BaseModel


DocumentType = Literal[
    "resume", "identity_document", "credit_card_statement", "bank_statement",
    "bill", "invoice", "receipt", "insurance_document", "other", "unknown",
]


class DocumentResponse(BaseModel):
    id: str
    filename: str
    size_bytes: int
    status: str
    document_type: DocumentType | None = None
    created_at: datetime
