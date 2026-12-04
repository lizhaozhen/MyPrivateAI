from datetime import date as CalendarDate
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from app.documents.schemas import DocumentResponse, DocumentType


TransactionKind = Literal["purchase", "payment", "refund", "fee", "interest", "other"]


class BillSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: DocumentType
    issuer: str | None = None
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    period_start: CalendarDate | None = None
    period_end: CalendarDate | None = None
    due_date: CalendarDate | None = None
    amount_due_cents: StrictInt | None = None
    minimum_payment_cents: StrictInt | None = None
    opening_balance_cents: StrictInt | None = None
    closing_balance_cents: StrictInt | None = None


class ExtractedTransaction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: CalendarDate | None = None
    description: str = Field(min_length=1)
    amount_cents: StrictInt
    kind: TransactionKind
    category: str | None = None
    excerpt: str = Field(min_length=1)


class TransactionBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transactions: list[ExtractedTransaction]


class TransactionDraft(ExtractedTransaction):
    page_number: int
    source_matched: bool
    category_overridden: bool = False
    category_override_revision: int = 0


class AnalysisDraft(BaseModel):
    summary: BillSummary
    summary_pages: list[int]
    transactions: list[TransactionDraft] = Field(default_factory=list)
    balance_difference_cents: int | None = None
    review_required: Literal[True] = True


class DocumentAnalysisResponse(BaseModel):
    document: DocumentResponse
    analysis: AnalysisDraft | None = None
    analysis_error: str | None = None
    category_names: dict[str, str] = Field(default_factory=dict)


class SavedStatement(BaseModel):
    document_id: str
    filename: str
    analysis: AnalysisDraft


class TransactionIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date: CalendarDate | None
    description: str
    amount_cents: StrictInt
    kind: TransactionKind

    @classmethod
    def from_row(cls, row: TransactionDraft) -> "TransactionIdentity":
        return cls.model_validate(row.model_dump(include=set(cls.model_fields)))

    def key(self) -> tuple:
        return self.date, self.description, self.amount_cents, self.kind


class TransactionCategoryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str
    transaction: TransactionIdentity
