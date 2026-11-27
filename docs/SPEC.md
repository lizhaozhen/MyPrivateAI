# MyPrivateAI — Product and Technical Spec

**Status:** Draft baseline  
**Purpose:** Define the product boundaries and the first implementation target. This spec is intended to evolve as each phase is approved and built.

## 1. Product goal

Build a personal assistant that stores a user's documents, financial records, and profile locally, and lets the user choose local or hosted chat inference. This is both a useful personal tool and a learning project. Build one working capability at a time; do not build the entire roadmap before validating the foundation.

## 2. Product principles

- Local-first by design: source documents, indexes, embeddings, profile values, and transaction data are stored locally.
- Chat inference can use a local model or a user-selected hosted provider; Ollama is the default.
- When hosted inference is selected, the user's question and retrieved excerpts used for the answer leave the device. This must be disclosed, explicitly enabled, and never used as a silent fallback.
- Embeddings remain local by default and are configured independently from the chat model.
- Offline operation is supported in local mode once dependencies and models have been installed.
- Use SQL for exact financial calculations; use retrieval for unstructured document content.
- Answers about documents should show sources and page references when available.
- Sensitive operations require explicit user review; the browser extension never submits forms.
- Prefer understandable, modular code and meaningful local logs that exclude private content.
- Learn the underlying RAG steps with a small manual implementation before adopting abstractions broadly.

## 3. Users and initial use case

The initial user is the owner of this local installation. The first use case is: import a PDF (for example, a policy, report, or contract), ask a question about it, and inspect a cited answer.

## 4. Scope by phase

### Phase 1 — Configurable PDF RAG (first deliverable)

- Local web UI and local FastAPI backend.
- Upload, list, and remove PDF documents.
- Parse PDF text locally; preserve document identity and page metadata.
- Chunk text, create local embeddings, and store/search vectors locally.
- Answer questions using the configured chat provider and retrieved passages; Ollama is the local default.
- Clearly indicate whether the configured provider is local or hosted before a query is sent.
- Return source document and page references; disclose when evidence is insufficient.
- Health/configuration visibility and useful errors that do not leak document text.

**Out of scope:** finance, agent workflows, browser extension, multi-user access, cloud sync, and production-grade encryption/key management. Hosted model providers are supported for inference only; source files and indexes remain local.

### Phase 2 — Finance and hybrid queries

- Import CSV and XLSX transaction files; add PDF statement extraction only after the structured import path is reliable.
- Normalize and persist transactions in SQLite, with validation and duplicate-import handling.
- Filter transactions by date/category and answer aggregate questions using parameterized SQL.
- Combine finance queries with document retrieval only where a question needs both.

### Phase 3 — Agent workflows

- Introduce LangGraph state, nodes, conditional routing, and local checkpointing.
- Provide narrowly scoped document-search and finance-query tools.
- Support multi-step requests and show which tools/results informed the response.
- Add human approval before sensitive or consequential actions; agent tools are read-only initially.

### Phase 4 — Chrome extension and profile

- Manifest V3 extension with a React side panel and local backend connection.
- Detect form labels/types and map them to an explicitly maintained local profile.
- Show proposed values and require user selection/confirmation before filling sensitive fields.
- Never auto-submit forms or perform transactions.

## 5. Phase 1 user stories and acceptance criteria

1. As a user, I can upload a supported PDF and see whether it was accepted or why it failed.
2. As a user, I can see imported documents and remove one from the knowledge base.
3. As a user, I can ask a natural-language question and receive an answer from my configured model provider.
4. As a user, I can inspect citations that identify the source PDF and page(s) for claims.
5. If no relevant evidence is found, the system says it cannot answer from the indexed sources instead of inventing a citation.
6. In local mode, document contents and questions are not sent to external AI services. Hosted mode is separately configured, disclosed, and never used as a fallback.
7. The UI identifies whether the selected chat model is local or hosted before sending a question; hosted use requires opt-in.
8. The UI reports unavailable local dependencies (for example, Ollama not running or model missing) with actionable, privacy-safe errors.

## 6. Proposed architecture

```text
React / TypeScript / Vite
        │ local HTTP API
FastAPI (Pydantic request/response schemas)
        ├── documents: upload, lifecycle, metadata
        ├── ingestion: PDF parsing, page tracking, chunking
        ├── retrieval: local embedding, ChromaDB search
        ├── rag: prompt assembly, provider adapter, citations
        └── storage/configuration: local paths and settings
             ├── local filesystem: original PDFs
             ├── ChromaDB: vectors and chunk metadata
             ├── SQLite: document registry and operational metadata
             ├── Ollama: local chat and embedding models
             └── Optional hosted chat providers, only when explicitly configured
```

The React client and future extension use the same versioned local API. Keep service boundaries small and avoid framework abstractions that obscure the ingestion/retrieval flow. LangChain is a later comparison/abstraction layer; LangGraph belongs in the agent phase, not the Phase 1 request path.

### Proposed repository layout

```text
.
├── README.md
├── docs/
│   ├── SPEC.md
│   └── DEVELOPMENT_PLAN.md
├── backend/
│   ├── pyproject.toml
│   └── app/
│       ├── main.py
│       ├── api/routes/
│       ├── core/                 # settings, paths, logging
│       ├── documents/            # schemas, registry, lifecycle
│       ├── ingestion/            # PDF parsing and chunking
│       ├── retrieval/            # embeddings and vector store
│       └── rag/                  # prompts, orchestration, citations
├── frontend/
│   ├── package.json
│   └── src/
│       ├── api/
│       ├── components/
│       └── features/             # documents and Q&A
├── data/                         # local runtime data; excluded from git
├── .env.example
└── .gitignore
```

Exact package and module choices may be adjusted during Phase 1 setup, while preserving the boundaries above.

## 7. Phase 1 API proposal

All routes are local and use JSON except file upload. Prefix: `/api`.

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/health` | App and local dependency readiness (no private content) |
| `POST` | `/documents` | Upload and index a PDF (`multipart/form-data`) |
| `GET` | `/documents` | List imported document metadata |
| `DELETE` | `/documents/{document_id}` | Remove original and indexed content |
| `POST` | `/rag/query` | Ask a question against indexed documents |

The query response should contain an answer and an array of citations with document ID/name, page number where known, and a short supporting excerpt. Pydantic schemas should validate inputs and outputs. Detailed schemas and status/error behavior will be finalized before endpoint implementation.

## 8. Local data and privacy design

- Keep runtime data under a configurable application data directory outside tracked source files.
- Maintain a document registry in SQLite; store originals in a documents directory and vectors in a local ChromaDB directory.
- Apply file type/size validation and safe generated filenames; never trust uploaded paths.
- Bind the backend to loopback by default and apply CORS/request restrictions appropriate to the local UI and extension.
- Do not include prompts, excerpts, filenames containing personal information, or profile/finance values in logs.
- No telemetry or silent remote API fallback. Hosted model requests only go to the configured provider after visible opt-in.
- Store provider API keys only in ignored local environment settings; never return them through the API or frontend.
- Hosted chat receives the question and retrieved excerpts needed for that answer. Original files and the local index are not sent as a whole.
- Encryption at rest, key storage, and threat model require a separate design before profile/finance data is introduced.

## 9. Local dependencies (proposed)

- Python and a project-local environment; FastAPI, Pydantic, and a local ASGI server.
- PDF text extraction library, chosen after checking page-level citation support and installation constraints.
- Local embedding model and vector storage library (ChromaDB in the proposed stack).
- Ollama runtime plus separately installed local chat and embedding models when using local inference.
- API credentials for a selected hosted chat provider.
- Node.js, React, TypeScript, and Vite for the UI.
- SQLite, available through Python's standard library.

Pin compatible package versions and document model names, disk requirements, install steps, and offline behavior during the Phase 1 setup task. Installing or downloading dependencies/models should be a deliberate setup action.

## 10. Open decisions to settle before implementation

- PDF parser and handling of scanned/image-only PDFs (initial release may explain that OCR is unsupported).
- Specific chat and embedding model defaults, minimum hardware expectations, and model setup UX.
- Maximum PDF size and whether indexing runs synchronously for the first version.
- Whether citations show full supporting excerpts or only a concise preview.
- Local API protection model for browser-extension origins and CSRF/request forgery risks.
- Encryption-at-rest approach before storing personal profile and financial data.

## 11. Initial defaults for Phase 1

These defaults start implementation and can be revised at a phase checkpoint:

- **PDF parsing:** PyMuPDF, extracting text page by page. Initial release supports text PDFs; OCR for scanned documents is deferred.
- **Chat provider:** configurable through local settings; default `ollama`. Planned adapters: Ollama, OpenAI, Anthropic, Gemini, and generic OpenAI-compatible APIs.
- **Embedding provider:** configured independently; default local Ollama. Hosted embeddings are not enabled by default.
- **Models and credentials:** configurable and stored only in local environment settings; never hard-coded or returned by the API.
- **Network behavior:** selecting a hosted chat provider is an explicit opt-in. The UI labels it as hosted and explains that prompts and retrieved excerpts are sent to it. No fallback to hosted inference is allowed.
- **Upload size:** 50 MiB maximum per PDF initially, configurable.
- **Runtime storage:** a configurable app data directory outside the source tree (default `~/.myprivateai`); source repository data is not used for personal documents or indexes.
- **Indexing:** synchronous for the first version, with an explicit in-progress UI state. Background jobs can follow if real usage needs them.
- **Citations:** document name and page number, plus a short supporting excerpt.
- **Python baseline:** Python 3.11 or newer for a current, maintainable dependency set.
