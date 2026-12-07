"""Keep production embeddings with their PostgreSQL document chunks."""

import json
from typing import Any

from app.core.database import database


def indexed_ids(collection: str, customer_id: str) -> set[str]:
    with database() as connection:
        rows = connection.execute("""
            SELECT DISTINCT e.document_id FROM document_embeddings e JOIN documents d ON d.id = e.document_id
            WHERE e.collection = :collection AND d.customer_id = :owner
        """, {"collection": collection, "owner": customer_id}).fetchall()
        return {row["document_id"] for row in rows}


def upsert(document_id: str, collection: str, chunks: list[dict], vectors: list[list[float]]) -> None:
    with database(write=True) as connection:
        connection.executemany("""
            INSERT INTO document_embeddings (document_id, chunk_index, collection, embedding)
            VALUES (:id, :chunk, :collection, CAST(:vector AS vector))
            ON CONFLICT (collection, document_id, chunk_index)
            DO UPDATE SET embedding = excluded.embedding
        """, [
            {
                "id": document_id, "chunk": row["chunk_index"], "collection": collection,
                "vector": json.dumps(vector, allow_nan=False),
            }
            for row, vector in zip(chunks, vectors, strict=True)
        ])


def search(collection: str, customer_id: str, vector: list[float], limit: int) -> list[dict[str, Any]]:
    with database() as connection:
        rows = connection.execute("""
            SELECT e.document_id, d.filename, c.chunk_index, c.page_number,
                   c.start_offset, c.end_offset, c.text,
                   e.embedding <=> CAST(:vector AS vector) AS distance
            FROM document_embeddings e
            JOIN document_chunks c ON c.document_id = e.document_id AND c.chunk_index = e.chunk_index
            JOIN documents d ON d.id = e.document_id
            WHERE e.collection = :collection AND d.customer_id = :owner
            ORDER BY distance, e.document_id, c.chunk_index
            LIMIT :limit
        """, {"collection": collection, "owner": customer_id, "vector": json.dumps(vector, allow_nan=False), "limit": limit})
        results = []
        for row in rows:
            metadata = dict(row)
            content = metadata.pop("text")
            distance = metadata.pop("distance")
            results.append({
                "id": f"{row['document_id']}:{row['chunk_index']}",
                "text": content, "distance": distance, "metadata": metadata,
            })
        return results
