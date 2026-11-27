"""Local PDF storage and a small SQLite registry."""

import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterator, List

from fastapi import HTTPException, UploadFile

from app.core.config import DATA_DIR, MAX_UPLOAD_MB

DOCUMENTS_DIR = DATA_DIR / "documents"
DATABASE_PATH = DATA_DIR / "myprivateai.sqlite3"
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(DATABASE_PATH))
    connection.row_factory = sqlite3.Row
    connection.execute(
        """CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL
        )"""
    )
    return connection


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
        "created_at": row["created_at"],
    }


async def add_pdf(upload: UploadFile) -> Dict[str, object]:
    filename = (upload.filename or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    if not filename or Path(filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=415, detail="Only PDF files are supported.")

    document_id = uuid.uuid4().hex
    DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
    target = DOCUMENTS_DIR / (document_id + ".pdf")
    size_bytes = 0
    prefix = bytearray()

    try:
        with target.open("wb") as output:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                size_bytes += len(chunk)
                if size_bytes > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail="PDF exceeds the configured upload limit.",
                    )
                if len(prefix) < 1024:
                    prefix.extend(chunk[: 1024 - len(prefix)])
                output.write(chunk)

        if b"%PDF-" not in prefix:
            raise HTTPException(status_code=415, detail="The uploaded file is not a valid PDF.")

        created_at = datetime.now(timezone.utc).isoformat()
        with _database() as connection:
            connection.execute(
                "INSERT INTO documents (id, filename, size_bytes, status, created_at) VALUES (?, ?, ?, ?, ?)",
                (document_id, filename, size_bytes, "uploaded", created_at),
            )
        return {
            "id": document_id,
            "filename": filename,
            "size_bytes": size_bytes,
            "status": "uploaded",
            "created_at": created_at,
        }
    except Exception:
        target.unlink(missing_ok=True)
        raise
    finally:
        await upload.close()


def list_documents() -> List[Dict[str, object]]:
    with _database() as connection:
        rows = connection.execute(
            "SELECT id, filename, size_bytes, status, created_at FROM documents ORDER BY created_at DESC"
        ).fetchall()
    return [_row_to_dict(row) for row in rows]


def remove_document(document_id: str) -> None:
    with _database() as connection:
        row = connection.execute(
            "SELECT id FROM documents WHERE id = ?", (document_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Document not found.")
        connection.execute("DELETE FROM documents WHERE id = ?", (document_id,))
    (DOCUMENTS_DIR / (document_id + ".pdf")).unlink(missing_ok=True)
