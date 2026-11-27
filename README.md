# MyPrivateAI

A local-first personal AI assistant for searching personal documents, understanding financial records, and reusing personal information—with privacy enforced by the architecture.

MyPrivateAI is also a hands-on learning project for local LLMs, retrieval-augmented generation (RAG), LangChain, LangGraph, hybrid vector/SQL search, and Chrome extensions. The project will be built incrementally; the first milestone is a working local PDF question-answering app.

## Privacy principles

- Personal documents, prompts, retrieved text, embeddings, and profile data stay on the user's computer.
- Inference, embedding, parsing, indexing, and retrieval run locally. No third-party AI API is used by default.
- The application should remain usable offline after dependencies and local models are installed.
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
          Ollama/local models      ChromaDB + SQLite       Local files
```

The backend will keep document processing, retrieval, model orchestration, finance, profile, and agent logic in separate modules. Start with a small manual RAG pipeline to make each step understandable, then introduce LangChain where it adds clear value and LangGraph for explicit multi-step workflows.

## Phase 1 target

Run the application locally, upload a PDF, ask a question about it, and receive an answer grounded in the PDF with citations. The complete workflow must work without sending document contents or questions to external AI services.

## Status

Planning and specification. Implementation has not started.
