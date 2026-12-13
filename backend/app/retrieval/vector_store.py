"""Index document chunks and search them with the configured vector index.

PostgreSQL deployments use pgvector; local SQLite installs use a Chroma folder.
"""

import logging
from typing import Any, Dict, List

from app.core.database import DatabaseError, database, uses_postgres
from app.core.errors import InvalidInputError, NotFoundError, ServiceUnavailableError
from app.providers.openai_api import create_embeddings
from app.retrieval.chroma_vectors import ChromaVectorIndex
from app.retrieval.postgres_vectors import PostgresVectorIndex
from app.retrieval.vector_index import COLLECTION_NAME, VectorIndex

logger = logging.getLogger("myprivateai.retrieval")


def _index() -> VectorIndex:
    if uses_postgres():
        return PostgresVectorIndex(COLLECTION_NAME)
    return ChromaVectorIndex(COLLECTION_NAME)


def _load_chunks(customer_id: str, document_id: str) -> list[dict]:
    with database(snapshot=True) as connection:
        exists = connection.execute(
            "SELECT 1 FROM documents WHERE id = :id AND customer_id = :owner",
            {"id": document_id, "owner": customer_id},
        ).fetchone()
        if exists is None:
            raise NotFoundError("Document not found.")
        rows = connection.execute("""
            SELECT c.chunk_index, c.page_number, c.start_offset, c.end_offset, c.text, d.filename
            FROM document_chunks c JOIN documents d ON d.id = c.document_id
            WHERE c.document_id = :id ORDER BY c.chunk_index
        """, {"id": document_id}).fetchall()
    return [dict(row) for row in rows]


def index_document(customer_id: str, document_id: str) -> Dict[str, int]:
    chunks = _load_chunks(customer_id, document_id)
    _set_document_status(customer_id, document_id, "indexing")
    try:
        if not chunks:
            raise InvalidInputError("Document has no text chunks to index.")
        vectors = create_embeddings([row["text"] for row in chunks])
        _index().upsert(document_id, chunks, vectors)
    except Exception:
        _set_document_status(customer_id, document_id, "index_failed")
        raise
    _set_document_status(customer_id, document_id, "indexed")
    logger.info("document_indexed", extra={"event": "document.indexed", "chunk_count": len(chunks)})
    return {"indexed_chunks": len(chunks)}


def _set_document_status(customer_id: str, document_id: str, status: str) -> None:
    with database(write=True) as connection:
        connection.execute(
            "UPDATE documents SET status = :status WHERE id = :id AND customer_id = :owner",
            {"status": status, "id": document_id, "owner": customer_id},
        )


def get_indexed_document_ids(customer_id: str, document_ids: list[str]) -> set[str] | None:
    """Return indexed document IDs, or None when the index cannot be read."""
    try:
        return _index().indexed_ids(customer_id, document_ids)
    except ServiceUnavailableError:
        return None
    except DatabaseError as error:
        logger.warning(
            "vector_index_open_failed",
            extra={"event": "retrieval.index_unavailable", "error_type": type(error).__name__},
        )
        return None


def delete_document_vectors(document_id: str) -> None:
    _index().delete(document_id)


def search_chunks(customer_id: str, query: str, limit: int = 5) -> List[Dict[str, Any]]:
    if not query.strip():
        raise InvalidInputError("Query must not be empty.")
    return _index().search(customer_id, lambda: create_embeddings([query])[0], limit)
