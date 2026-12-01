# MyPrivateAI

[English](README.md) | [简体中文](README.zh-CN.md)

A local-first personal AI assistant for searching personal documents, understanding financial records, and reusing personal information, with configurable local or hosted chat models.

MyPrivateAI is also a hands-on learning project for local LLMs, retrieval-augmented generation (RAG), LangChain, LangGraph, hybrid vector/SQL search, and Chrome extensions. The project will be built incrementally; the first milestone is a working local PDF question-answering app.

## Privacy principles

- Original documents, indexes, transaction data, and profile data are stored locally by default.
- Chat and embedding providers are configurable independently. Ollama can run both locally; OpenAI remains available as a hosted option.
- PDF files, indexes, and SQLite data are stored locally. With OpenAI, extracted chunks and RAG questions/passages are sent to OpenAI. With Ollama configured for both providers, chat and embeddings run on this Mac.
- The UI discloses this hosted processing. There is no silent fallback to another provider.
- Sensitive actions, including personal-data autofill, require user review. The extension must never submit forms.
- Logs and errors must not expose private content. Local API access must be restricted and validated.

## Planned capabilities

1. **Document Q&A:** import local documents, search them, answer questions with source and page references.
2. **Personal finance:** import transaction records and answer spending questions with SQL-backed calculations.
3. **Task agent:** combine document and finance tools in multi-step workflows with approval checkpoints.
4. **Browser assistance:** suggest and fill web form fields from a local profile after user review.

See [the product and technical spec](docs/SPEC.md) and [the development plan](docs/DEVELOPMENT_PLAN.md) for scope, architecture, and acceptance criteria.

The first browser-assistance slice is a local Chrome side-panel extension for reviewing and filling job application fields. See the [English setup guide](docs/CHROME_EXTENSION.md) or [中文说明](docs/CHROME_EXTENSION.zh-CN.md).

## Planned architecture

```text
React + TypeScript UI ──────┐
                            ├── FastAPI local REST API
Chrome extension ──────────┘       ├── Documents / RAG
                                    ├── Finance / SQL
                                    ├── Agent workflows
                                    └── Profile
                                         │
               ┌─────────────────────────┼──────────────────────┐
        OpenAI chat + embeddings Local files
        ChromaDB + SQLite       OpenAI API
```

The backend will keep document processing, retrieval, model orchestration, finance, profile, and agent logic in separate modules. Start with a small manual RAG pipeline to make each step understandable, then introduce LangChain where it adds clear value and LangGraph for explicit multi-step workflows.

## Phase 1 target

Run the application locally, upload a PDF, ask a question about it, and receive an answer grounded in the PDF with citations. OpenAI currently provides embeddings and answer generation; the UI discloses which document passages leave the device.

## Model configuration

OpenAI remains the default. For local chat and embeddings with Ollama, follow the [local model setup guide](docs/LOCAL_MODELS.md). It includes model downloads suitable for this 8 GB Apple Silicon Mac and the exact backend command. Keep `.env` private and never commit it.

## Local development

Requirements: Python 3.11+ (the current setup uses Python 3.12), Node.js 20+, npm, and an OpenAI API key with API access enabled.

```bash
# Terminal 1: API
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2: web UI
cd frontend
npm install
npm run dev
```

The API binds to loopback. The UI uses system fonts and calls only local `/api` routes.

Copy `.env.example` to `.env` and set the API key. PDFs are parsed locally and chunks are stored in SQLite; indexing sends chunks to OpenAI Embeddings and saves vectors in local Chroma. `POST /api/documents/{document_id}/index` builds the index, while `POST /api/search` searches it. `POST /api/rag/query` retrieves passages, sends the question and passages to OpenAI, then returns the answer and citations. See [RAG basics](docs/RAG_BASICS.en.md) for details.

Backend logs are JSON lines written to standard output. Request records include the route template, method, status code, and duration; document events include byte/page/chunk counts. Logs exclude request bodies, filenames, and document content. In Docker, view them with `docker compose logs -f backend`. Logging uses Python's standard `logging` handlers so additional sinks such as Elastic can be added centrally later.

### Local PDF tests

The synthetic two-page sample at `backend/tests/fixtures/example.pdf` is used to check extracted text, page references, chunk boundaries, and upload persistence.

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```

## Docker Compose

Docker Compose runs the FastAPI backend and React/Vite frontend in separate containers. It publishes both ports on `127.0.0.1` only and stores uploaded files plus SQLite data in the persistent `myprivateai_data` volume.

```bash
cp .env.example .env
docker compose up --build
```

Open `http://localhost:5173`. Stop the services with `docker compose down`; the named data volume remains. To remove the stored PDFs, SQLite database, and Chroma index as well, run `docker compose down -v`. Compose passes the API key from `.env` to the backend; model downloads are not needed.

## CI/CD

GitHub Actions runs backend tests, the frontend production build, and Docker image builds on every push and pull request. It does not publish images or deploy to a server yet; those steps depend on the deployment target.

For automatic development updates, start the stack with `docker compose up --build -d`, then run `docker compose watch` in a terminal and leave it running. Backend Python changes rebuild the backend image; frontend source changes use Vite hot reload; dependency or Dockerfile changes rebuild the affected image. Docker Compose Watch requires Compose 2.22.0 or later.

The current Compose file has two services: `backend` and `frontend`. Chroma runs as an embedded persistent Python client inside the backend container, and SQLite is a database file accessed directly by the backend; both live on the `/data` named volume. Neither needs its own service in this setup. The backend contacts OpenAI over HTTPS for embeddings and answer generation. See [RAG basics](docs/RAG_BASICS.en.md) for the index data flow.

## Status

Phase 1A–1D are implemented: upload, local page-aware PDF parsing, SQLite chunk storage, OpenAI embeddings, persistent Chroma search, and grounded answer/citation API. The web UI now supports upload, indexing, and document questions.
