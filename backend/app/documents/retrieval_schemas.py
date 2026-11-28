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
