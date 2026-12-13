from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from fastapi import UploadFile
from starlette.concurrency import run_in_threadpool

from app.billing.category_settings import read_settings
from app.billing.extraction import analyze_pages
from app.billing.schemas import DocumentAnalysisResponse
from app.billing.store import save_statement
from app.core.config import LLM_BASE_URL, LLM_PROVIDER
from app.core.database import DatabaseError
from app.core.errors import AppError, ServiceUnavailableError
from app.customers.sessions import CustomerSession
from app.documents.metadata import get_document, set_document_type
from app.documents.schemas import DocumentResponse
from app.documents.service import store_pdf_with_pages
from app.documents.storage import PdfStorage
from app.ingestion.parser import ParsedPage, extract_pages

LOCAL_MODEL_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}


async def analyze_upload(upload: UploadFile, storage: PdfStorage, session: CustomerSession) -> DocumentAnalysisResponse:
    metadata, pages = await store_pdf_with_pages(upload, storage, session)
    return await _analyze(str(metadata["customer_id"]), DocumentResponse.model_validate(metadata), pages)


def _read_saved_pages(document_id: str, storage: PdfStorage) -> list[ParsedPage]:
    with TemporaryDirectory() as scratch:
        path = storage.materialize(f"{document_id}.pdf", Path(scratch) / "document.pdf")
        return extract_pages(path)


async def analyze_saved_pdf(customer_id: str, document_id: str, storage: PdfStorage) -> DocumentAnalysisResponse:
    metadata = await run_in_threadpool(get_document, customer_id, document_id)
    document = DocumentResponse.model_validate(metadata)
    try:
        pages = await run_in_threadpool(_read_saved_pages, document.id, storage)
    except (OSError, ValueError):
        return DocumentAnalysisResponse(document=document, analysis_error="Could not read the saved PDF.")
    return await _analyze(customer_id, document, pages)


async def _analyze(customer_id: str, document: DocumentResponse, pages: list[ParsedPage]) -> DocumentAnalysisResponse:
    try:
        if LLM_PROVIDER == "ollama" and urlsplit(LLM_BASE_URL).hostname not in LOCAL_MODEL_HOSTS:
            raise ServiceUnavailableError("Configure a local Ollama model for document analysis.")
        settings = await run_in_threadpool(read_settings, customer_id)
        analysis = await run_in_threadpool(analyze_pages, pages, settings)
    except AppError as error:
        return DocumentAnalysisResponse(document=document, analysis_error=error.detail)
    document_type = analysis.summary.kind
    await run_in_threadpool(set_document_type, customer_id, document.id, document_type)
    document = document.model_copy(update={"document_type": document_type})
    if document_type == "credit_card_statement":
        try:
            analysis = await run_in_threadpool(save_statement, customer_id, document, analysis)
        except (OSError, DatabaseError):
            return DocumentAnalysisResponse(
                document=document, analysis=analysis,
                analysis_error="Could not save the statement to Bills.",
            )
    return DocumentAnalysisResponse(document=document, analysis=analysis, category_names=settings.categories)
