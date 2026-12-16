# Tech stack

[简体中文](TECH_STACK.zh-CN.md)

**At a glance:** Python 3.12 · FastAPI · Pydantic · OpenAI Responses API · Ollama · tool calling · RAG · Chroma · pgvector · PostgreSQL · SQLite · PyMuPDF · TypeScript · React 19 · Next.js 16 · Tailwind CSS 4 · shadcn/ui · Recharts · pytest · Vitest · Playwright · Docker Compose · GitHub Actions · Terraform · Azure Container Apps · Azure Blob Storage · OIDC

Each entry says what the technology does in this project. For why the AI parts are built this way, see [AI design](ai/AI_DESIGN.md).

## AI and LLM

| Technology | Used for | Where |
| --- | --- | --- |
| OpenAI Responses API | Statement extraction, Q&A answers and assistant tool calls | [`providers/openai_api.py`](../backend/app/providers/openai_api.py) |
| OpenAI embeddings (`text-embedding-3-small`) | Embedding document chunks and questions | [`providers/openai_api.py`](../backend/app/providers/openai_api.py) |
| Ollama | Local chat and embeddings, with no data leaving the machine | [`providers/ollama_api.py`](../backend/app/providers/ollama_api.py) · [Local models](ai/LOCAL_MODELS.md) |
| Function / tool calling | A provider-neutral agent loop with typed tools and confirmation before writes, built without an agent framework | [`assistant/`](../backend/app/assistant) · [`providers/tool_chat.py`](../backend/app/providers/tool_chat.py) |
| Structured output with Pydantic | Schema-validated extraction, retry on invalid JSON, tool argument schemas | [`billing/extraction.py`](../backend/app/billing/extraction.py) |
| RAG | Page-aware chunking, vector search filtered by owner, answers with citations | [`ingestion/chunking.py`](../backend/app/ingestion/chunking.py) · [`rag/service.py`](../backend/app/rag/service.py) · [RAG pipeline](ai/RAG.md) |
| Chroma | Local persistent vector index | [`retrieval/chroma_vectors.py`](../backend/app/retrieval/chroma_vectors.py) |
| pgvector | Vector search on PostgreSQL in the cloud deployment | [`retrieval/postgres_vectors.py`](../backend/app/retrieval/postgres_vectors.py) |
| PyMuPDF | Extracting PDF text page by page, and rows that keep column positions for statements | [`ingestion/parser.py`](../backend/app/ingestion/parser.py) |

## Backend

| Technology | Used for |
| --- | --- |
| Python 3.12, FastAPI, Uvicorn | REST API, dependency injection for storage and sessions, OpenAPI docs at `/docs` |
| Pydantic | Request, response, extraction and tool argument models |
| SQLite and PostgreSQL (psycopg 3) | One repository layer with plain SQL for both databases, no ORM |
| Numbered schema migrations | Versioned changes for both databases in one transaction, with a PostgreSQL advisory lock against concurrent runs |
| Authlib | OIDC sign-in (authorization code with PKCE), for example Google |
| SlowAPI and limits | Per-process and per-customer rate limits and concurrency limits |
| httpx2 | HTTP client for model providers |
| Structured JSON logging | Event logs without request bodies, file names or document content |

## Frontend

| Technology | Used for |
| --- | --- |
| TypeScript, React 19, Next.js 16 (App Router) | Workspace pages, server-side data loading and the `/api` proxy to FastAPI |
| Tailwind CSS 4, shadcn/ui, Radix UI, lucide-react | Design system and accessible components |
| Recharts | Monthly spending and net worth charts |
| Chrome extension (Manifest V3) | Side panel that suggests job application answers from indexed documents |

## Testing and quality

| Technology | Used for |
| --- | --- |
| pytest | 147 backend tests with synthetic PDFs and scripted model responses, run on SQLite and on a real pgvector database in CI |
| Vitest and Testing Library | Frontend component and helper tests |
| Extraction evaluation | Synthetic statements with exact answers, scored for recall, exact amounts and reconciliation, with tokens and latency per model |
| Assistant evaluation | Fixed questions run through the real tool-calling loop over fictional data, checking tool choice, arguments, figures and refusals |
| Playwright | End-to-end tests through the real frontend and backend against a fake model server |
| Ruff, ESLint, TypeScript | Linting and type checking |
| Size limits | At most 200 lines per file and 50 lines per function, checked in CI |

## DevOps and cloud

| Technology | Used for |
| --- | --- |
| Docker and Docker Compose | Local stack, live reload with Compose Watch, an isolated end-to-end stack |
| GitHub Actions | CI, image builds and smoke tests, dependency audit, separate CD for frontend, backend and infrastructure |
| Dependabot | Weekly updates for pip, npm, Actions and Docker images |
| Terraform (azurerm, AzAPI) | Remote state, identities, Key Vault, Container Apps and storage as code |
| Azure Container Apps | Hosting the frontend and an internal backend |
| Azure Blob Storage, Azure Database for PostgreSQL | PDF storage, records and vectors in the cloud |
| GitHub OIDC to Azure, managed identities, Key Vault | Deployments and runtime access without stored cloud credentials |
| GitHub Container Registry | Private images deployed by digest |

## Security and privacy

- Guest and OIDC accounts, HTTP-only session cookies, every query scoped to the customer.
- Origin checks on state-changing requests and rate limits on model and upload endpoints.
- Documents treated as untrusted input in prompts. Writes proposed by the assistant need the user's confirmation.
- Local-first by default: with Ollama, documents and questions stay on the machine.
