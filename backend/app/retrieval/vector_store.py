"""OpenAI embeddings and local Chroma or PostgreSQL vector search."""

import hashlib
import logging
from threading import Lock
from typing import Any, Dict, List

from fastapi import HTTPException

from app.core.config import EMBEDDING_MODEL, EMBEDDING_PROVIDER, VECTOR_DIR
from app.core.database import DatabaseError, database, uses_postgres
from app.providers.openai_api import create_embeddings
from app.retrieval import postgres_vectors

COLLECTION_NAME = f"doc_chunks_{EMBEDDING_PROVIDER}_" + hashlib.sha256(
    EMBEDDING_MODEL.encode()
).hexdigest()[:12]
logger = logging.getLogger("myprivateai.retrieval")
_collection_lock = Lock()


def _collection() -> Any:
    try:
        import chromadb
    except ImportError as error:
        raise HTTPException(
            status_code=503, detail="Install backend requirements to enable vector search."
        ) from error
    # Chroma registers its shared system before the Rust bindings finish starting.
    with _collection_lock:
        try:
            VECTOR_DIR.mkdir(parents=True, exist_ok=True)
            client = chromadb.PersistentClient(path=str(VECTOR_DIR))
            return client.get_or_create_collection(
                COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
            )
        except Exception as error:
            logger.warning(
                "vector_index_open_failed",
                extra={"event": "retrieval.index_unavailable", "error_type": type(error).__name__},
            )
            raise HTTPException(status_code=503, detail="The local vector index is unavailable.") from error


def _load_chunks(customer_id: str, document_id: str) -> list[dict]:
    with database(snapshot=True) as connection:
        exists = connection.execute(
            "SELECT 1 FROM documents WHERE id = :id AND customer_id = :owner",
            {"id": document_id, "owner": customer_id},
        ).fetchone()
        if exists is None:
            raise HTTPException(status_code=404, detail="Document not found.")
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
            raise HTTPException(status_code=422, detail="Document has no text chunks to index.")
        _upsert_chunks(document_id, chunks)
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
    if uses_postgres():
        try:
            return postgres_vectors.indexed_ids(COLLECTION_NAME, customer_id)
        except DatabaseError as error:
            logger.warning(
                "vector_index_open_failed",
                extra={"event": "retrieval.index_unavailable", "error_type": type(error).__name__},
            )
            return None
    if not VECTOR_DIR.exists():
        return set()
    try:
        collection = _collection()
    except HTTPException as error:
        if error.status_code != 503:
            raise
        return None
    scope = {"document_id": {"$in": document_ids}}
    metadata = collection.get(where=scope, include=["metadatas"]).get("metadatas") or []
    return {item["document_id"] for item in metadata if item and "document_id" in item}


def _upsert_chunks(document_id: str, chunks: list[dict]) -> None:
    texts = [row["text"] for row in chunks]
    vectors = create_embeddings(texts)
    if uses_postgres():
        postgres_vectors.upsert(document_id, COLLECTION_NAME, chunks, vectors)
        return
    collection = _collection()
    ids = [f"{document_id}:{row['chunk_index']}" for row in chunks]
    metadata = [
        {
            "document_id": document_id,
            "filename": row["filename"],
            "chunk_index": row["chunk_index"],
            "page_number": row["page_number"],
            "start_offset": row["start_offset"],
            "end_offset": row["end_offset"],
        }
        for row in chunks
    ]
    collection.upsert(ids=ids, embeddings=vectors, metadatas=metadata, documents=texts)


def delete_document_vectors(document_id: str) -> None:
    if uses_postgres() or not VECTOR_DIR.exists():
        return
    collection = _collection()
    collection.delete(where={"document_id": document_id})


def search_chunks(customer_id: str, query: str, limit: int = 5) -> List[Dict[str, Any]]:
    if not query.strip():
        raise HTTPException(status_code=422, detail="Query must not be empty.")
    if uses_postgres():
        if not postgres_vectors.indexed_ids(COLLECTION_NAME, customer_id):
            return []
        vector = create_embeddings([query])[0]
        return postgres_vectors.search(COLLECTION_NAME, customer_id, vector, limit)
    if not VECTOR_DIR.exists():
        return []
    with database() as connection:
        documents = connection.execute(
            "SELECT id FROM documents WHERE customer_id = :owner", {"owner": customer_id}
        ).fetchall()
    if not documents:
        return []
    collection = _collection()
    scope = {"document_id": {"$in": [row["id"] for row in documents]}}
    if not collection.get(where=scope, limit=1, include=[]).get("ids"):
        return []
    vector = create_embeddings([query])[0]
    result = collection.query(
        query_embeddings=[vector], n_results=limit, where=scope,
        include=["documents", "metadatas", "distances"],
    )
    return _flatten_result(result)


def _flatten_result(result: Dict[str, Any]) -> List[Dict[str, Any]]:
    ids = result.get("ids", [[]])[0]
    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]
    return [
        {"id": item_id, "text": text, "metadata": metadata, "distance": distance}
        for item_id, text, metadata, distance in zip(ids, documents, metadatas, distances, strict=False)
    ]
