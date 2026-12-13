"""The interface every vector index implements, and the shared collection name."""

import hashlib
from collections.abc import Callable
from typing import Any, Protocol

from app.core.config import EMBEDDING_MODEL, EMBEDDING_PROVIDER

# One collection per embedding provider and model, so vectors of different sizes never mix.
COLLECTION_NAME = f"doc_chunks_{EMBEDDING_PROVIDER}_" + hashlib.sha256(
    EMBEDDING_MODEL.encode()
).hexdigest()[:12]


class VectorIndex(Protocol):
    """Store chunk embeddings and search them within one customer's documents.

    Methods raise ``ServiceUnavailableError`` or ``DatabaseError`` when the
    index cannot be opened.
    """

    def indexed_ids(self, customer_id: str, document_ids: list[str]) -> set[str]:
        """Return which documents have vectors; may include other documents of the customer."""

    def upsert(self, document_id: str, chunks: list[dict], vectors: list[list[float]]) -> None:
        """Insert or replace one document's chunk vectors."""

    def delete(self, document_id: str) -> None:
        """Remove a document's vectors."""

    def search(
        self, customer_id: str, embed_query: Callable[[], list[float]], limit: int,
    ) -> list[dict[str, Any]]:
        """Return the closest chunks. Call ``embed_query`` only when there is something to search."""
