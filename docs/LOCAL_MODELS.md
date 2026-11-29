# Local models with Ollama

[English](LOCAL_MODELS.md) | [简体中文](LOCAL_MODELS.zh-CN.md)

This setup runs chat and document embeddings on your Mac through Ollama. No OpenAI API key is needed. Your machine is an Apple M1 MacBook Air with 8 GB memory, so start with small models.

## 1. Install Ollama and download models

Install the Apple Silicon macOS app from [Ollama's official download page](https://ollama.com/download/mac), then open it. In Terminal:

```bash
ollama pull qwen3.5:2b
ollama pull embeddinggemma
ollama list
```

`qwen3.5:2b` is the chat model; `embeddinggemma` turns document passages into searchable vectors. Ollama lists these at roughly 2.7–3.1 GB and 622 MB respectively, before runtime memory and disk overhead. The first download needs internet; inference runs locally afterward.

On an 8 GB Mac, close memory-heavy apps while trying it. Ollama keeps a model loaded for a short idle period by default, so repeated requests are faster. Chat and embedding models may both occupy memory during that period. Watch Activity Monitor's Memory Pressure; if it stays red or the Mac becomes unresponsive, stop Ollama or configure a shorter keep-alive period. Download size is not the full runtime memory requirement.

## 2. Run the backend with both local providers

From the repository root, use a terminal where Ollama is running:

```bash
cd backend
MYPRIVATEAI_LLM_PROVIDER=ollama \
MYPRIVATEAI_LLM_MODEL=qwen3.5:2b \
MYPRIVATEAI_LLM_BASE_URL=http://127.0.0.1:11434 \
MYPRIVATEAI_EMBEDDING_PROVIDER=ollama \
MYPRIVATEAI_EMBEDDING_MODEL=embeddinggemma \
MYPRIVATEAI_EMBEDDING_BASE_URL=http://127.0.0.1:11434 \
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

No API key is required. In another terminal, run the UI:

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173`. Check Ollama itself at `http://127.0.0.1:11434/api/tags`. The app's health route should report provider `ollama` and scope `local`.

## Existing Docker data

On macOS, run Ollama and this backend natively for Apple GPU acceleration. Docker Desktop does not pass the Mac GPU through to Linux containers. Native backend storage may differ from Compose's `myprivateai_data` volume, so documents already uploaded in Docker will not automatically appear in the native app; re-upload them for this setup. `docker compose down` preserves the named volume.

Ollama's local server listens on loopback by default. Keep the base URL at `127.0.0.1`; do not expose its unauthenticated API on `0.0.0.0`. Ollama's [privacy FAQ](https://docs.ollama.com/faq) also documents `OLLAMA_NO_CLOUD=1` to disable Ollama cloud features.

## Changing embedding models

Vectors are specific to the embedding model. This app uses a separate Chroma collection per embedding provider and model. After changing either setting, re-index each document from the Library. Existing vectors remain in their old collection; the UI will show documents without vectors in the active collection as parsed and ready to re-index.
