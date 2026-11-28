# MyPrivateAI End-to-End Flow

[English](ARCHITECTURE_FLOW.en.md) | [简体中文](ARCHITECTURE_FLOW.zh-CN.md)

This diagram describes the current PDF RAG implementation. **Configurable** items are controlled by environment variables or requests. **Optional/planned** capabilities are not implemented components today.

```mermaid
flowchart TD
    USER[User] --> UI[React frontend]
    UI -->|Upload PDF| API[FastAPI backend]
    API --> PARSE[Extract PDF text locally<br/>keep page numbers]
    PARSE --> CHUNK[Chunk text<br/>current: 900 characters, 120 overlap]
    CHUNK --> SQL[(SQLite<br/>document registry and text chunks)]
    API --> PDF[(Local PDF files)]

    UI -->|Build index| API
    SQL -->|Read chunks| API
    API -->|Text chunks| EMBED[Embedding API<br/>current: OpenAI]
    EMBED -->|Vectors| API
    API --> VDB[(Local Chroma<br/>vectors, text copies, metadata)]

    UI -->|Question| API
    API -->|Question| EMBED
    EMBED -->|Question vector| API
    API -->|Similarity search top-k<br/>default 5; request can override| VDB
    VDB -->|Matching chunks, pages, distances| API
    API -->|Question and matching passages| LLM[Answer model API<br/>current: OpenAI Responses]
    LLM -->|Answer| API
    API -->|Answer and citations| UI

    CFG[Configurable: model names, API URLs, API key, data directory, upload size] -.-> EMBED
    CFG -.-> LLM
    CFG -.-> SQL
    OPT[Optional/planned: local or other compatible providers, OCR, standalone Chroma service] -.-> API
```

## Current implementation and configuration

- **Model provider:** A provider setting exists, but the code currently supports only `openai`. Local models and other compatible APIs are not implemented yet.
- **Answer model:** `MYPRIVATEAI_LLM_MODEL` and `MYPRIVATEAI_LLM_BASE_URL`; OpenAI Responses API is the current default.
- **Embedding model:** `MYPRIVATEAI_EMBEDDING_MODEL` and `MYPRIVATEAI_EMBEDDING_BASE_URL`; the default is `text-embedding-3-small`. Answer and embedding models can be configured separately.
- **API key:** `MYPRIVATEAI_LLM_API_KEY` is passed to the backend. Embeddings currently use the same key.
- **Local data:** `MYPRIVATEAI_DATA_DIR` controls where PDFs, SQLite, and Chroma data live; Docker Compose mounts `/data` by default.
- **Upload limit:** `MYPRIVATEAI_MAX_UPLOAD_MB`, defaulting to 50 MB.
- **Chunking:** The current implementation targets 900 characters per chunk with 120 characters of overlap. These values are not environment-configurable.
- **Retrieval count:** Search returns 5 results by default; a request can override `limit`.
- **OCR:** OCR for scanned PDFs is not supported yet.
- **Deployment:** Chroma is currently an embedded persistent client in the backend, and SQLite is a local database file. Neither needs a separate container. A standalone Chroma service is an optional deployment direction.
