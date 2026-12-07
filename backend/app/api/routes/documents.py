from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile, status

from app.billing.schemas import DocumentAnalysisResponse
from app.billing.store import remove_legacy_statement
from app.billing.upload import analyze_saved_pdf, analyze_upload
from app.customers.dependencies import Customer, OptionalCustomer, UploadSession
from app.documents.schemas import DocumentResponse
from app.documents.service import get_pdf_storage, list_documents, remove_document, store_pdf_with_pages
from app.documents.storage import PdfStorage

router = APIRouter(prefix="/documents", tags=["documents"])
Storage = Annotated[PdfStorage, Depends(get_pdf_storage)]


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(storage: Storage, session: UploadSession, file: UploadFile = File(...)) -> DocumentResponse:
    document, _ = await store_pdf_with_pages(file, storage, session)
    return document


@router.post("/analyze", response_model=DocumentAnalysisResponse, status_code=status.HTTP_201_CREATED)
async def analyze_document(storage: Storage, session: UploadSession, file: UploadFile = File(...)) -> DocumentAnalysisResponse:
    return await analyze_upload(file, storage, session)


@router.post("/{document_id}/analyze", response_model=DocumentAnalysisResponse)
async def analyze_existing_document(document_id: str, storage: Storage, customer: Customer) -> DocumentAnalysisResponse:
    return await analyze_saved_pdf(customer, document_id, storage)


@router.get("", response_model=list[DocumentResponse])
def get_documents(customer: OptionalCustomer) -> list[DocumentResponse]:
    return list_documents(customer) if customer else []


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str, storage: Storage, customer: Customer) -> None:
    remove_document(customer, document_id, storage)
    remove_legacy_statement(document_id)
