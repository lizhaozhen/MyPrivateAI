# MyPrivateAI — Development Plan

[English](DEVELOPMENT_PLAN.md) | [简体中文](DEVELOPMENT_PLAN.zh-CN.md)

Small increments, each with a visible result. This plan prioritizes the first end-to-end local PDF RAG workflow; later features build on the same modular backend.

## Phase 0 — Project decisions and setup

**Outcome:** A reproducible local development environment and agreed Phase 1 boundaries.

1. Confirm the proposed repository layout and API surface in `SPEC.md`.
2. Choose the PDF parser, local embedding model, chat provider/model, and supported operating environment.
3. Define runtime data paths, configuration variables, and `.gitignore` rules for private data/model artifacts.
4. Scaffold FastAPI and React/Vite apps with a local health screen and documented startup commands.
5. Verify the backend can report app/model readiness without disclosing user data.

**Started:** Initial repository scaffold, loopback-only development API configuration, local runtime settings, and a system-font UI shell are in place. Python 3.12.16 is installed and `backend/.venv` uses it. Backend and test dependencies are installed. Phase 1's Python baseline is 3.11+.

**Phase 1A progress:** PDF upload, size/type validation, SQLite metadata, listing, removal, and the matching UI are implemented. Uploads are parsed locally before they are marked `parsed`.

**Checkpoint:** Both apps start locally; setup instructions are sufficient to reproduce the environment.

## Phase 1 — PDF ingestion and local RAG

### 1A. Document registry and upload

- Define Pydantic schemas and SQLite document metadata model.
- Add PDF-only upload validation, safe IDs/names, configurable size limit, and stored-file lifecycle.
- Implement list and delete APIs, including cleanup of associated vectors.
- Add UI upload control, document list, progress/status, and removal action.

**Checkpoint:** A PDF can be added, listed, and removed; invalid files produce clear errors.

### 1B. Parsing, page tracking, and chunking

- Extract text page by page using the selected local parser.
- Define deterministic chunk boundaries and overlap; retain document ID, page, and chunk metadata.
- Handle empty, encrypted, malformed, and image-only PDFs with explicit outcomes.
- Keep ingestion status/error metadata so failed imports are understandable and retryable.

**Implemented:** PyMuPDF extracts text with one-based page numbers. Page-local chunks use a 900-character size and 120-character overlap, preserve source page/offset metadata, and are stored in SQLite. Empty, unreadable, encrypted, and image-only PDFs return clear errors; OCR remains unsupported. A synthetic two-page fixture and API tests are in `backend/tests/`.

**Checkpoint:** A sample PDF produces inspectable page-aware chunks without sending content off-device.

### 1C. Local embedding and vector indexing

- Configure the local embedding model through environment/config settings, independently from the chat provider.
- Persist vectors and metadata in a local ChromaDB collection.
- Implement similarity search with a small retrieval service boundary.
- Make re-indexing and document deletion idempotent; avoid orphaned vectors.

**Implemented:** `POST /api/documents/{document_id}/index` sends SQLite chunks to the OpenAI Embeddings API and stores vectors plus page/document metadata in persistent Chroma. `POST /api/search` returns ranked text, metadata, and distance. `POST /api/rag/query` retrieves passages, sends the question and passages to OpenAI Responses, and returns an answer with citations. Removing a document also deletes its Chroma records. Chat and embedding models are configured independently. The UI supports upload, indexing, and questions; it discloses hosted processing. See [RAG basics](RAG_BASICS.en.md).

**Checkpoint:** A query retrieves relevant chunks and their original page/document metadata. Indexing is explicit, so PDF upload remains available if the OpenAI key is not configured.

### 1D. Grounded answer generation

- Implement prompt construction that includes only retrieved local passages and clear grounding instructions.
- Use the OpenAI Responses API for grounded answer generation; return actionable errors when credentials or model access are unavailable.
- Clearly label outbound question/context transfer in the UI.
- Return citations linked to document/page and supporting text; handle no-evidence results.
- Add `/api/rag/query` request/response schemas and API error mapping.

**Checkpoint:** API answers a question about an imported PDF and provides inspectable references.

### 1E. Complete user workflow and privacy review

- Build the Q&A interface with answer, citations, loading state, and recoverable errors.
- Verify upload → index → ask → inspect citations → delete end to end.
- Review normal runtime code/config for accidental external service calls and private-data logging.
- Document OpenAI key/model setup and current PDF/OCR limitations.

**Phase 1 acceptance:** The flow works with OpenAI; answers cite the source PDF/page where available; missing evidence is reported honestly. The UI discloses hosted processing. No silent provider fallback.

## Phase 2 — Financial records and hybrid retrieval

1. Specify a normalized transaction schema and import validation rules.
2. Import CSV, then XLSX; report row-level errors and handle duplicate imports.
3. Store transactions in SQLite and expose date/category filters.
4. Implement parameterized SQL query services for totals, comparisons, and transaction listings.
5. Add finance UI and finance API; clearly distinguish calculated results from document evidence.
6. Add hybrid workflows only for questions requiring both SQL facts and document context.

**Checkpoint:** A user can import records and verify spending totals against listed transactions.

## Phase 3 — LangGraph assistant workflows

1. Define a bounded agent state and explicit workflow graph.
2. Wrap document search and finance query services as read-only tools.
3. Add conditional routing for document-only, finance-only, and combined questions.
4. Add local checkpointing, failure handling, and clear tool/result summaries.
5. Add human approval nodes before introducing any sensitive write operation.

**Checkpoint:** A multi-step request can find and compare local records with traceable evidence and safe failure behavior.

## Phase 4 — Profile and Chrome extension

1. Define profile fields, local storage protection, and encryption/key-management design.
2. Add profile API and UI for review/edit/delete.
3. Create Manifest V3 extension and React side panel with explicitly permitted local API access.
4. Detect field labels/types and map only supported fields to profile values.
5. Present suggestions, require confirmation for sensitive values, then fill selected fields.
6. Confirm that the extension never submits forms and communicates only with the local backend.

**Checkpoint:** User-approved form filling works on a test page without transmitting profile data externally.

## Working agreements for each increment

- Keep each change small enough to review and explain.
- Agree on unresolved behavior at the phase checkpoint before expanding scope.
- Add focused unit/integration coverage for core services as their behavior is implemented.
- Record setup steps, configuration, data paths, limitations, and privacy-relevant changes alongside the feature.
- Do not add cloud AI fallback or silently turn on network access.

## Immediate next step

Configure an OpenAI API key locally, then run the live PDF upload → indexing → retrieval → answer → citation workflow against the configured OpenAI models. The automated API-boundary test currently uses mocked OpenAI responses.
