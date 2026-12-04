"""Local PDF storage and a small SQLite registry."""

import logging
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List

from fastapi import HTTPException, UploadFile

from app.core.config import DATA_DIR, DATABASE_PATH
from app.ingestion.chunking import TextChunk, chunk_pages
from app.ingestion.parser import ParsedPage, extract_pages
from app.ingestion.upload import save_pdf_upload
from app.retrieval.vector_store import delete_document_vectors, get_indexed_document_ids

DOCUMENTS_DIR = DATA_DIR / "documents"
logger = logging.getLogger("myprivateai.documents")


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(DATABASE_PATH))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute(
        """CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            document_type TEXT
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS document_chunks (
            id INTEGER PRIMARY KEY,
            document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            chunk_index INTEGER NOT NULL,
            page_number INTEGER NOT NULL,
            start_offset INTEGER NOT NULL,
            end_offset INTEGER NOT NULL,
            text TEXT NOT NULL,
            UNIQUE(document_id, chunk_index)
        )"""
    )
    _ensure_document_type_column(connection)
    return connection


def _ensure_document_type_column(connection: sqlite3.Connection) -> None:
    query = "SELECT 1 FROM pragma_table_info('documents') WHERE name = 'document_type'"
    if connection.execute(query).fetchone() is not None:
        return
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        if connection.execute(query).fetchone() is None:
            connection.execute("ALTER TABLE documents ADD COLUMN document_type TEXT")


@contextmanager
def _database() -> Iterator[sqlite3.Connection]:
    connection = _connect()
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def _row_to_dict(row: sqlite3.Row) -> Dict[str, object]:
    return {
        "id": row["id"],
        "filename": row["filename"],
        "size_bytes": row["size_bytes"],
        "status": row["status"],
        "document_type": row["document_type"],
        "created_at": row["created_at"],
    }


def _safe_filename(value: str) -> str:
    return value.replace("\\", "/").rsplit("/", 1)[-1].strip()


def _store_document(
    document_id: str, filename: str, size_bytes: int, created_at: str, chunks: List[TextChunk]
) -> None:
    with _database() as connection:
        connection.execute(
            "INSERT INTO documents (id, filename, size_bytes, status, created_at) VALUES (?, ?, ?, ?, ?)",
            (document_id, filename, size_bytes, "parsed", created_at),
        )
        connection.executemany(
            "INSERT INTO document_chunks (document_id, chunk_index, page_number, start_offset, end_offset, text) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (document_id, item.chunk_index, item.page_number, item.start_offset, item.end_offset, item.text)
                for item in chunks
            ],
        )


async def add_pdf(upload: UploadFile) -> Dict[str, object]:
    document, _ = await store_pdf_with_pages(upload)
    return document


async def store_pdf_with_pages(upload: UploadFile) -> tuple[Dict[str, object], list[ParsedPage]]:
    filename = _safe_filename(upload.filename or "")
    if not filename or Path(filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=415, detail="Only PDF files are supported.")

    document_id = uuid.uuid4().hex
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
    target = DOCUMENTS_DIR / (document_id + ".pdf")
    try:
        size_bytes = await save_pdf_upload(upload, target)
        pages = extract_pages(target)
        chunks = chunk_pages(pages)
        created_at = datetime.now(timezone.utc).isoformat()
        _store_document(document_id, filename, size_bytes, created_at, chunks)
        logger.info(
            "document_parsed",
            extra={
                "event": "document.parsed",
                "size_bytes": size_bytes,
                "page_count": len(pages),
                "chunk_count": len(chunks),
            },
        )
        return {
            "id": document_id,
            "filename": filename,
            "size_bytes": size_bytes,
            "status": "parsed",
            "created_at": created_at,
        }, pages
    except ValueError as error:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(error)) from error
    except sqlite3.Error as error:
        target.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500, detail="Could not save parsed PDF data to local SQLite."
        ) from error
    except OSError as error:
        target.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500, detail="Could not save the uploaded PDF locally."
        ) from error
    except Exception:
        target.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()


def list_documents() -> List[Dict[str, object]]:
    with _database() as connection:
        rows = connection.execute("SELECT * FROM documents ORDER BY created_at DESC").fetchall()
    indexed_ids = get_indexed_document_ids()
    if indexed_ids is None:
        return [_row_to_dict(row) for row in rows]
    legacy_ids = [row["id"] for row in rows if row["status"] == "parsed" and row["id"] in indexed_ids]
    stale_ids = [row["id"] for row in rows if row["status"] == "indexed" and row["id"] not in indexed_ids]
    with _database() as connection:
        connection.executemany(
            "UPDATE documents SET status = 'indexed' WHERE id = ? AND status = 'parsed'",
            [(document_id,) for document_id in legacy_ids],
        )
        connection.executemany(
            "UPDATE documents SET status = 'parsed' WHERE id = ? AND status = 'indexed'",
            [(document_id,) for document_id in stale_ids],
        )
    return [
        {
            **_row_to_dict(row),
            "status": "indexed" if row["id"] in legacy_ids else (
                "parsed" if row["id"] in stale_ids else row["status"]
            ),
        }
        for row in rows
    ]


def remove_document(document_id: str) -> None:
    with _database() as connection:
        row = connection.execute(
            "SELECT id FROM documents WHERE id = ?", (document_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))
    delete_document_vectors(document_id)
    (DOCUMENTS_DIR / (document_id + ".pdf")).unlink(missing_ok=True)
    logger.info("document_deleted", extra={"event": "document.deleted"})
