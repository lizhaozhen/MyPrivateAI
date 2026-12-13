"""Local vector index in a Chroma folder under the data directory."""

import logging
from collections.abc import Callable
from threading import Lock
from typing import Any

from app.core.config import VECTOR_DIR
from app.core.database import database
from app.core.errors import ServiceUnavailableError

logger = logging.getLogger("myprivateai.retrieval")
_collection_lock = Lock()


def _collection(name: str) -> Any:
    try:
        import chromadb
    except ImportError as error:
        raise ServiceUnavailableError("Install backend requirements to enable vector search.") from error
    # Chroma registers its shared system before the Rust bindings finish starting.
    with _collection_lock:
        try:
            VECTOR_DIR.mkdir(parents=True, exist_ok=True)
            client = chromadb.PersistentClient(path=str(VECTOR_DIR))
            return client.get_or_create_collection(name, metadata={"hnsw:space": "cosine"})
        except Exception as error:
            logger.warning(
                "vector_index_open_failed",
                extra={"event": "retrieval.index_unavailable", "error_type": type(error).__name__},
            )
            raise ServiceUnavailableError("The local vector index is unavailable.") from error


def _customer_scope(customer_id: str) -> dict | None:
    with database() as connection:
        documents = connection.execute(
            "SELECT id FROM documents WHERE customer_id = :owner", {"owner": customer_id}
        ).fetchall()
    if not documents:
        return None
    return {"document_id": {"$in": [row["id"] for row in documents]}}


def _flatten_result(result: dict[str, Any]) -> list[dict[str, Any]]:
    ids = result.get("ids", [[]])[0]
    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]
    return [
        {"id": item_id, "text": text, "metadata": metadata, "distance": distance}
        for item_id, text, metadata, distance in zip(ids, documents, metadatas, distances, strict=False)
    ]


class ChromaVectorIndex:
    def __init__(self, collection: str) -> None:
        self.collection = collection

    def indexed_ids(self, customer_id: str, document_ids: list[str]) -> set[str]:
        if not VECTOR_DIR.exists():
            return set()
        scope = {"document_id": {"$in": document_ids}}
        metadata = _collection(self.collection).get(where=scope, include=["metadatas"]).get("metadatas") or []
        return {item["document_id"] for item in metadata if item and "document_id" in item}

    def upsert(self, document_id: str, chunks: list[dict], vectors: list[list[float]]) -> None:
        metadata = [
            {"document_id": document_id, "filename": row["filename"], "chunk_index": row["chunk_index"],
             "page_number": row["page_number"], "start_offset": row["start_offset"], "end_offset": row["end_offset"]}
            for row in chunks
        ]
        _collection(self.collection).upsert(
            ids=[f"{document_id}:{row['chunk_index']}" for row in chunks],
            embeddings=vectors, metadatas=metadata, documents=[row["text"] for row in chunks],
        )

    def delete(self, document_id: str) -> None:
        if VECTOR_DIR.exists():
            _collection(self.collection).delete(where={"document_id": document_id})

    def search(self, customer_id: str, embed_query: Callable[[], list[float]], limit: int) -> list[dict[str, Any]]:
        if not VECTOR_DIR.exists():
            return []
        scope = _customer_scope(customer_id)
        if scope is None:
            return []
        collection = _collection(self.collection)
        if not collection.get(where=scope, limit=1, include=[]).get("ids"):
            return []
        result = collection.query(
            query_embeddings=[embed_query()], n_results=limit, where=scope,
            include=["documents", "metadatas", "distances"],
        )
        return _flatten_result(result)
