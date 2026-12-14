# MyPrivateAI architecture

[简体中文](ARCHITECTURE_FLOW.zh-CN.md)

The React/TypeScript frontend uses Next.js. Credit Cards has a fixed responsive statement view and a separate category management page at `/credit-cards/categories`. It calls the FastAPI backend through local `/api` routes. Docker Compose runs the two services separately and publishes them on loopback.

The diagram shows the local defaults. Azure uses Blob Storage for PDFs and PostgreSQL with pgvector for persisted records and search. [Backend configuration](AZURE_BACKEND.md)

```mermaid
flowchart LR
    UI[Documents and Credit Cards] --> API[FastAPI]
    API --> PDF[Local PDF files]
    API --> PARSE[PyMuPDF text extraction]
    PARSE --> DB[(SQLite library and text chunks)]
    PARSE --> AI[Configured chat model]
    AI --> CHECK[Schema validation and reconciliation]
    CHECK --> STATEMENTS[(SQLite statements and transactions)]
    API --> RULES[(SQLite categories and rules)]
    STATEMENTS --> BILLS[Credit Cards views]
    RULES --> BILLS
    DB --> EMBED[Configured embedding provider]
    EMBED --> CHROMA[(Local Chroma)]
    CHROMA --> RAG[Document Q&A with citations]
    RAG --> AI
```

## Main paths

| Flow | API | Behaviour |
| --- | --- | --- |
| PDF analysis | `POST /api/documents/analyze`, `POST /api/documents/{id}/analyze` | Saves or reuses the PDF, detects document type and extracts transaction drafts from supported documents. Credit card statement drafts are saved automatically. |
| Credit Cards | `GET /api/bills/statements` | Reads saved drafts and applies the current category catalogue and description rules. |
| Monthly spending | `GET /api/finance/monthly-summary?start=YYYY-MM&end=YYYY-MM` | Groups categorised card transactions and manual expense payments by calendar month and currency. [Finance](FINANCE.md) |
| Manual expenses | `GET`, `POST /api/finance/expenses`, `PUT`, `DELETE /api/finance/expenses/{id}` | Saves one-off and repeating expenses that are not on a credit card in the configured database. |
| Assets and liabilities | `GET`, `POST /api/finance/accounts`, `PUT`, `DELETE /api/finance/accounts/{id}`, `POST /api/finance/accounts/{id}/balances`, `DELETE /api/finance/accounts/{id}/balances/{date}`, `GET /api/finance/net-worth` | Saves accounts with dated balances and totals net worth at each month end. [Assets and liabilities](ASSETS.md) |
| Category editing | `GET /api/bills/categories`, `PUT /api/bills/categories`, `PATCH /api/bills/statements/{id}/transactions/{index}/category` | Saves category definitions and bulk rules in the configured database, and individual overrides in the transaction rows. Edits retain original amounts and descriptions. |
| Assistant | `POST /api/assistant/messages`, `POST /api/assistant/actions/{id}/confirm`, `POST /api/assistant/actions/{id}/cancel` | Runs a tool-calling loop over the conversation the browser sends. Read tools answer from the user's data; write tools store a proposed action that runs only after the user confirms it. [Assistant](ASSISTANT.md) |
| Document search and Q&A | `POST /api/documents/{id}/index`, `POST /api/search`, `POST /api/rag/query` | Indexes text chunks in Chroma locally or pgvector on PostgreSQL. Q&A retrieves matching passages and includes page references in the response. |

## Errors

Services, providers and storage code raise domain errors from [`app/core/errors.py`](../backend/app/core/errors.py), such as `NotFoundError`, `InvalidInputError`, `ProviderResponseError` and `ServiceUnavailableError`, and do not import FastAPI's `HTTPException`. Each class sets its `status_code`. [`app/api/errors.py`](../backend/app/api/errors.py) turns any `AppError` into a `{"detail": "..."}` response with that status, which is the same shape the frontend already reads. Only routes and FastAPI dependencies use `HTTPException` directly. Code that catches errors from a lower layer catches `AppError` or a specific subclass.

## Storage and processing boundaries

- **SQLite** keeps the document registry, extracted text chunks, document type and index status, plus credit card statements, transactions, the user's category catalogue and rules. The repository provides the initial category catalogue in JSON.
- **Local files** hold PDFs under `documents/` and any legacy statement JSON under `finance/statements/`. Chroma persists its collections under `vectors/`. Docker mounts these paths under `/data`.
- **Model providers** are configured separately for chat and embeddings. OpenAI is the default; Ollama is supported for both. With hosted OpenAI configured, bill analysis sends extracted page text, indexing sends chunks, and Q&A sends the question and retrieved passages.
- **Validation** uses structured models, original-page excerpt matching and integer-cent reconciliation. A matching balance confirms the aggregate only. Credit Cards labels results as drafts for review.

See the [PDF and Credit Cards implementation](DOCUMENT_ANALYSIS.md), [RAG walkthrough](RAG_BASICS.md) and [developer guide](DEVELOPMENT.md).

The App Router serves Overview at `/` and the workspace pages at `/assistant`, `/documents`, `/credit-cards`, `/finance` and `/assets`. The previous `/bills` URLs redirect to `/credit-cards`. The frontend rewrites `/api/*` requests to FastAPI.

The Credit Cards route reads statements and category settings from FastAPI at request time, with a timeout and caching disabled. A successful empty response shows “No saved statements”; a failed request shows an error and a retry link.

Documents also loads library metadata from FastAPI at request time. For an optional local folder mount at `/data`, see the [developer guide](DEVELOPMENT.md#move-docker-data-to-a-mac-folder).
