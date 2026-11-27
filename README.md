# MyPrivateAI

A local-first personal AI assistant for searching personal documents, understanding financial records, and reusing personal information, with configurable local or hosted chat models.

MyPrivateAI is also a hands-on learning project for local LLMs, retrieval-augmented generation (RAG), LangChain, LangGraph, hybrid vector/SQL search, and Chrome extensions. The project will be built incrementally; the first milestone is a working local PDF question-answering app.

## Privacy principles

- Original documents, indexes, transaction data, and profile data are stored locally by default.
- The chat model is configurable: local Ollama is the default, and cloud providers can be selected explicitly.
- In local mode, prompts and retrieved passages stay on this device. In cloud mode, the question and passages used to answer it are sent to the selected provider; the app must make that choice visible and never silently fall back to a cloud service.
- Embeddings remain local by default. No cloud embedding provider is called unless separately configured.
- The application should remain usable offline in local mode after dependencies and local models have been installed.
- Sensitive actions, including personal-data autofill, require user review. The extension must never submit forms.
- Logs and errors must not expose private content. Local API access must be restricted and validated.

## Planned capabilities

1. **Document Q&A:** import local documents, search them, answer questions with source and page references.
2. **Personal finance:** import transaction records and answer spending questions with SQL-backed calculations.
3. **Task agent:** combine document and finance tools in multi-step workflows with approval checkpoints.
4. **Browser assistance:** suggest and fill web form fields from a local profile after user review.

See [the product and technical spec](docs/SPEC.md) and [the development plan](docs/DEVELOPMENT_PLAN.md) for scope, architecture, and acceptance criteria.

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
        Configurable chat       Local embeddings       Local files
        Ollama or hosted API     ChromaDB + SQLite
```

The backend will keep document processing, retrieval, model orchestration, finance, profile, and agent logic in separate modules. Start with a small manual RAG pipeline to make each step understandable, then introduce LangChain where it adds clear value and LangGraph for explicit multi-step workflows.

## Phase 1 target

Run the application locally, upload a PDF, ask a question about it, and receive an answer grounded in the PDF with citations. With the default local model, no document content or question is sent to an external AI service. Hosted models are an explicit, disclosed option.

## Model configuration

Copy `.env.example` to `.env`. Set `MYPRIVATEAI_LLM_PROVIDER` to `ollama` (default), `openai`, `anthropic`, `gemini`, or `openai_compatible`; set the model name and, for cloud services, an API key. Keep `.env` private and never commit it. Provider integration is being added in stages; see the spec for the planned behavior.

## Local development

Requirements: Python 3.11+ (the current setup uses Python 3.12), Node.js 20+, and npm. Ollama and model downloads are needed only when using local inference; they are not installed or downloaded automatically.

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

Copy `.env.example` to `.env` to adjust the local data directory, upload limit, or model configuration. Uploaded PDFs are stored locally, parsed page by page, and split into local SQLite chunks. Embedding and semantic search are the next steps.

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

Open `http://localhost:5173`. Stop the services with `docker compose down`; the named data volume remains. To remove the stored PDFs and database as well, run `docker compose down -v`. For local Ollama running on the Mac host, Compose uses `http://host.docker.internal:11434` by default; set `MYPRIVATEAI_DOCKER_LLM_BASE_URL` in `.env` to override it. Docker images build the app but do not install Ollama or download model weights.

## Status

Phase 1A/1B are in progress: upload, local page-aware PDF parsing, and SQLite chunk storage are implemented. Local embeddings and vector search are next.
