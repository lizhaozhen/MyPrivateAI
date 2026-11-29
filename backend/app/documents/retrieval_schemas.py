from typing import Any, Dict, List

from pydantic import BaseModel, Field


class IndexResponse(BaseModel):
    indexed_chunks: int


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    limit: int = Field(default=5, ge=1, le=20)


class SearchResult(BaseModel):
    id: str
    text: str
    metadata: Dict[str, Any]
    distance: float


class SearchResponse(BaseModel):
    results: List[SearchResult]


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    limit: int = Field(default=5, ge=1, le=10)


class Citation(BaseModel):
    document_id: str
    filename: str
    page_number: int
    excerpt: str
    distance: float


class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation]


class AutofillField(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    label: str = Field(min_length=1, max_length=240)
    field_type: str = Field(max_length=40)
    placeholder: str = Field(default="", max_length=240)
    autocomplete: str = Field(default="", max_length=120)
    required: bool = False
    options: List[str] = Field(default_factory=list, max_length=60)


class AutofillRequest(BaseModel):
    fields: List[AutofillField] = Field(min_length=1, max_length=40)


class AutofillSuggestion(BaseModel):
    field_id: str
    value: str = Field(max_length=2000)
    source_refs: List[int] = Field(default_factory=list)


class AutofillResponse(BaseModel):
    suggestions: List[AutofillSuggestion]
    citations: List[Citation]
    message: str = ""
