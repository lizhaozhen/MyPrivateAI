from fastapi import APIRouter

from app.customers.dependencies import Customer, OptionalCustomer
from app.documents.retrieval_schemas import (
    AutofillRequest,
    AutofillResponse,
    IndexResponse,
    QueryRequest,
    QueryResponse,
    SearchRequest,
    SearchResponse,
)
from app.jobs.autofill import suggest_values
from app.rag.service import answer_question
from app.retrieval.vector_store import index_document, search_chunks

router = APIRouter(tags=["retrieval"])


@router.post("/documents/{document_id}/index", response_model=IndexResponse)
def index_uploaded_document(document_id: str, customer: Customer) -> IndexResponse:
    return index_document(customer, document_id)


@router.post("/search", response_model=SearchResponse)
def search_documents(request: SearchRequest, customer: OptionalCustomer) -> SearchResponse:
    return {"results": search_chunks(customer, request.query, request.limit) if customer else []}


@router.post("/rag/query", response_model=QueryResponse)
def query_documents(request: QueryRequest, customer: OptionalCustomer) -> QueryResponse:
    if customer is None:
        return {"answer": "No indexed document passages are available yet.", "citations": []}
    return answer_question(customer, request.question, request.limit)


@router.post("/autofill/suggest", response_model=AutofillResponse)
def suggest_autofill_values(request: AutofillRequest, customer: Customer) -> AutofillResponse:
    return suggest_values(customer, request.fields)
