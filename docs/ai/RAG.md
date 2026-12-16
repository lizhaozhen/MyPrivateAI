# RAG pipeline: chunking, embeddings and vector search

[简体中文](RAG.zh-CN.md)

This document describes how MyPrivateAI indexes and searches PDFs. For how retrieval fits with the other model calls, see [AI design](AI_DESIGN.md). The values are project defaults, not industry standards; they can be tuned against actual retrieval results.

## 1. From PDF to chunks

1. PyMuPDF extracts text locally, one page at a time, and keeps one-based page numbers.
2. The project's own Python function, `chunk_pages`, splits text by character count; it does not call a dedicated chunking library.
3. The target is 900 characters per chunk with about 120 characters of overlap. It prefers whitespace or newline boundaries and never crosses a PDF page.
4. SQLite stores each chunk's text, document ID, page, chunk index, and character offsets.

There is no single standard chunking method. Fixed character windows are simple but do not equal model tokens. Sentence or paragraph boundaries read more naturally; token-based chunking matches model context limits more closely; recursive chunking tries larger boundaries before falling back to smaller ones. Chunking can later be customized around semantics, sections, pages, or token counts. Large chunks can reduce retrieval precision; tiny chunks may lose context. Overlap preserves context across boundaries but increases storage and duplicate matches.

## 2. What is an embedding?

An embedding model maps text to a list of numbers called a vector. Semantically similar text tends to have nearby vectors. Document chunks and user queries need compatible embedding models and vector dimensions to be compared.

MyPrivateAI configures embedding and chat models separately. By default it calls OpenAI's embeddings endpoint with `text-embedding-3-small` and the Responses API for answers. Either can run locally with Ollama instead. [Local models](LOCAL_MODELS.md)

## 3. What the vector store keeps

SQLite is the source of truth for text and document relationships. Chroma is the persistent local vector index. Each Chroma record has:

- **ID:** built from document ID and chunk index for repeatable updates and deletion.
- **Embedding:** the chunk's floating-point vector.
- **Metadata:** document ID, chunk index, page, and character offsets for filtering and citations.
- **Document:** an optional text copy that can be returned as the matched passage.

Keeping the canonical text in SQLite and a searchable copy in Chroma makes retrieval results easy to inspect. Deleting a document must remove records from both stores. Both are stored under the configured local data directory, outside Git.

In code, [`vector_index.py`](../../backend/app/retrieval/vector_index.py) defines the `VectorIndex` interface: `indexed_ids`, `upsert`, `delete` and `search`. [`chroma_vectors.py`](../../backend/app/retrieval/chroma_vectors.py) implements it with Chroma for local SQLite installs, and [`postgres_vectors.py`](../../backend/app/retrieval/postgres_vectors.py) implements it with pgvector when `MYPRIVATEAI_DATABASE_URL` is set. [`vector_store.py`](../../backend/app/retrieval/vector_store.py) chooses the implementation in `_index()` and keeps the shared steps: loading chunks, creating embeddings and updating document status. `search` receives a function that creates the query embedding, and each index calls it only when the customer has indexed vectors, so an empty library makes no embedding request.

## 4. Query flow and result shape

1. The same embedding model converts the user's question to a query vector.
2. Chroma ranks the nearest top-k records by vector distance and can filter on metadata such as document ID.
3. Results can include IDs, distances, metadata, and requested text. A smaller distance generally means closer vectors; it is not a probability that an answer is correct.
4. Q&A numbers the passages as [1], [2] with document name and page, passes them to the chat model and returns the answer with citations. [Code](../../backend/app/rag/service.py)

Chroma `query` performs similarity ranking. `get` reads by ID or filter without semantic ranking. The Python client groups batched results by field (`ids`, `documents`, `metadatas`, `distances`) and then by query.

## 5. Status

- Implemented: local PDF extraction, page-aware chunking, chunk storage, Chroma or pgvector indexing, per-customer filtering, and answers with citations. The Assistant uses the same search as its `search_documents` tool.
- With a hosted provider, the question and retrieved passages are sent to it; the question UI says so.
- Not yet: scanned PDFs (OCR), hybrid keyword search, reranking and a retrieval evaluation set.

## References

- [OpenAI Embeddings API](https://platform.openai.com/docs/api-reference/embeddings/create)
- [OpenAI Responses API](https://platform.openai.com/docs/api-reference/responses/create)
- [Chroma query and get](https://docs.trychroma.com/docs/querying-collections/query-and-get)
