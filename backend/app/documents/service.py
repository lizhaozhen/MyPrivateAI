"""Parse uploaded PDFs and coordinate document metadata with PDF storage."""

import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from app.core.config import DATA_DIR, PDF_STORAGE
from app.customers.sessions import CustomerSession, customer_for_upload
from app.core.database import DatabaseError, database, for_update
from app.documents.storage import LocalPdfStorage, PdfStorage
from app.ingestion.chunking import TextChunk, chunk_pages
from app.ingestion.parser import ParsedPage, extract_pages
from app.ingestion.upload import save_pdf_upload
from app.retrieval.vector_store import delete_document_vectors, get_indexed_document_ids

DOCUMENTS_DIR = DATA_DIR / "documents"
logger = logging.getLogger("myprivateai.documents")


def get_pdf_storage() -> PdfStorage:
    if PDF_STORAGE == "local":
        return LocalPdfStorage(DOCUMENTS_DIR)
    if PDF_STORAGE == "azure":
        from app.documents.azure_storage import azure_pdf_storage

        return azure_pdf_storage()
    raise ValueError("MYPRIVATEAI_PDF_STORAGE must be local or azure.")


def _safe_filename(value: str) -> str:
    return value.replace("\\", "/").rsplit("/", 1)[-1].strip()


def _store_document(document: dict[str, object], chunks: list[TextChunk], session: CustomerSession) -> None:
    with database(write=True) as connection:
        document["customer_id"] = customer_for_upload(connection, session)
        connection.execute("""
            INSERT INTO documents (id, filename, size_bytes, status, created_at, document_type, customer_id)
            VALUES (:id, :filename, :size_bytes, :status, :created_at, :document_type, :customer_id)
        """, document)
        if chunks:
            connection.executemany("""
                INSERT INTO document_chunks (
                    document_id, chunk_index, page_number, start_offset, end_offset, text
                ) VALUES (:document_id, :chunk_index, :page_number, :start_offset, :end_offset, :text)
            """, [
                {
                    "document_id": document["id"], "chunk_index": item.chunk_index,
                    "page_number": item.page_number, "start_offset": item.start_offset,
                    "end_offset": item.end_offset, "text": item.text,
                }
                for item in chunks
            ])


def _parse_and_store(
    storage: PdfStorage, target: Path, filename: str, size_bytes: int, session: CustomerSession,
) -> tuple[dict[str, object], list[ParsedPage]]:
    pages = extract_pages(target)
    chunks = chunk_pages(pages)
    document_id = uuid.uuid4().hex
    object_name = f"{document_id}.pdf"
    document = {
        "id": document_id,
        "filename": filename,
        "size_bytes": size_bytes,
        "status": "parsed",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "document_type": None,
    }
    try:
        storage.save(object_name, target)
        _store_document(document, chunks, session)
    except (OSError, DatabaseError, HTTPException):
        try:
            storage.delete(object_name)
        except OSError:
            logger.warning("document_cleanup_failed", extra={"event": "document.cleanup_failed"})
        raise
    logger.info(
        "document_parsed",
        extra={
            "event": "document.parsed",
            "size_bytes": size_bytes,
            "page_count": len(pages),
            "chunk_count": len(chunks),
        },
    )
    return document, pages


async def store_pdf_with_pages(
    upload: UploadFile, storage: PdfStorage, session: CustomerSession,
) -> tuple[dict[str, object], list[ParsedPage]]:
    try:
        filename = _safe_filename(upload.filename or "")
        if not filename or Path(filename).suffix.lower() != ".pdf":
            raise HTTPException(status_code=415, detail="Only PDF files are supported.")
        with TemporaryDirectory() as scratch:
            target = Path(scratch) / "upload.pdf"
            size_bytes = await save_pdf_upload(upload, target)
            return await run_in_threadpool(_parse_and_store, storage, target, filename, size_bytes, session)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except DatabaseError as error:
        raise HTTPException(status_code=500, detail="Could not save parsed PDF data.") from error
    except OSError as error:
        raise HTTPException(status_code=500, detail="Could not save the uploaded PDF.") from error
    finally:
        await upload.close()


def list_documents(customer_id: str) -> list[dict[str, object]]:
    with database() as connection:
        rows = connection.execute(
            "SELECT * FROM documents WHERE customer_id = :owner ORDER BY created_at DESC",
            {"owner": customer_id},
        ).fetchall()
    if not rows:
        return []
    indexed_ids = get_indexed_document_ids(customer_id, [row["id"] for row in rows])
    if indexed_ids is None:
        return [dict(row) for row in rows]
    updates = []
    documents = []
    for row in rows:
        current = row["status"]
        status = current
        if current in {"parsed", "indexed"}:
            status = "indexed" if row["id"] in indexed_ids else "parsed"
        if status != current:
            updates.append({"id": row["id"], "status": status, "previous": current, "owner": customer_id})
        documents.append({**dict(row), "status": status})
    if updates:
        with database(write=True) as connection:
            connection.executemany("""
                UPDATE documents SET status = :status WHERE id = :id AND status = :previous AND customer_id = :owner
            """, updates)
    return documents


def remove_document(customer_id: str, document_id: str, storage: PdfStorage) -> None:
    with database(write=True) as connection:
        query = for_update(connection, "SELECT id FROM documents WHERE id = :id AND customer_id = :owner")
        row = connection.execute(query, {"id": document_id, "owner": customer_id}).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        try:
            storage.delete(f"{row['id']}.pdf")
        except OSError as error:
            raise HTTPException(status_code=503, detail="Could not delete the saved PDF.") from error
        connection.execute(
            "DELETE FROM documents WHERE id = :id AND customer_id = :owner",
            {"id": document_id, "owner": customer_id},
        )
    delete_document_vectors(document_id)
    logger.info("document_deleted", extra={"event": "document.deleted"})
