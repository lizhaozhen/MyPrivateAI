from fastapi import APIRouter

from app.documents.retrieval_schemas import (
    AutofillRequest, AutofillResponse, IndexResponse, QueryRequest, QueryResponse,
    SearchRequest, SearchResponse,
)
from app.autofill import suggest_values
from app.rag.service import answer_question
from app.retrieval.vector_store import index_document, search_chunks

router = APIRouter(tags=["retrieval"])


@router.post("/documents/{document_id}/index", response_model=IndexResponse)
def index_uploaded_document(document_id: str) -> IndexResponse:
    return index_document(document_id)


@router.post("/search", response_model=SearchResponse)
def search_documents(request: SearchRequest) -> SearchResponse:
    return {"results": search_chunks(request.query, request.limit)}


@router.post("/rag/query", response_model=QueryResponse)
def query_documents(request: QueryRequest) -> QueryResponse:
    return answer_question(request.question, request.limit)


@router.post("/autofill/suggest", response_model=AutofillResponse)
def suggest_autofill_values(request: AutofillRequest) -> AutofillResponse:
    return suggest_values(request.fields)
