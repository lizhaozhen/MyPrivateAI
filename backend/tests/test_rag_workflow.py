from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.core import database as db_module
from app.documents import service
from app.main import app
from app.providers import openai_api
from app.retrieval import chroma_vectors, vector_store
from app.retrieval.vector_index import COLLECTION_NAME

SAMPLE_PDF = Path(__file__).parent / "fixtures" / "example.pdf"


@pytest.fixture
def rag_client(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(service, "DOCUMENTS_DIR", tmp_path / "documents")
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "myprivateai.sqlite3")
    monkeypatch.setattr(chroma_vectors, "VECTOR_DIR", tmp_path / "vectors")
    with TestClient(app) as client:
        yield client


def _mock_openai(monkeypatch):
    calls = []

    def fake_post(url, headers, json, timeout):
        calls.append((url, headers, json))
        if url.endswith("/embeddings"):
            data = [
                {"index": index, "embedding": [1.0, 0.0, 0.0]}
                for index, _ in enumerate(json["input"])
            ]
            body = {"data": data}
        else:
            body = {"output_text": "The annual premium is 420 dollars [1]."}
        request = httpx2.Request("POST", url)
        return httpx2.Response(200, json=body, request=request)

    monkeypatch.setattr(openai_api, "LLM_API_KEY", "test-key")
    monkeypatch.setattr(openai_api.httpx2, "post", fake_post)
    return calls


def test_upload_index_search_and_answer_with_citation(rag_client, monkeypatch):
    calls = _mock_openai(monkeypatch)
    uploaded = rag_client.post(
        "/api/documents", files={"file": ("example.pdf", SAMPLE_PDF.read_bytes(), "application/pdf")}
    )
    assert uploaded.status_code == 201
    document = uploaded.json()

    indexed = rag_client.post(f"/api/documents/{document['id']}/index")
    assert indexed.status_code == 200
    assert indexed.json()["indexed_chunks"] > 0
    assert rag_client.get("/api/documents").json()[0]["status"] == "indexed"

    answer = rag_client.post(
        "/api/rag/query", json={"question": "What is the annual premium?", "limit": 3}
    )
    assert answer.status_code == 200
    result = answer.json()
    assert "420 dollars" in result["answer"]
    assert result["citations"][0]["filename"] == "example.pdf"
    assert result["citations"][0]["page_number"] == 1
    prompt = calls[-1][2]["input"]
    assert "What is the annual premium?" in prompt
    assert "annual premium is 420 dollars" in prompt
    assert calls[0][0].endswith("/embeddings")
    assert calls[-1][0].endswith("/responses")
    assert calls[0][1]["Authorization"] == "Bearer test-key"
    assert calls[0][2]["model"] == "text-embedding-3-small"
    assert calls[-1][2]["model"] == "gpt-6-luna"
    assert calls[-1][2]["store"] is False


def test_failed_index_is_logged_and_can_be_retried(rag_client, monkeypatch, caplog):
    failing = {"enabled": True}
    caplog.set_level("WARNING", logger="myprivateai.provider")
    monkeypatch.setattr(openai_api, "LLM_API_KEY", "test-key")

    def fake_post(url, headers, json, timeout):
        request = httpx2.Request("POST", url)
        if url.endswith("/embeddings") and failing["enabled"]:
            return httpx2.Response(
                429, json={"error": {"code": "insufficient_quota"}}, request=request
            )
        if url.endswith("/embeddings"):
            data = [{"index": i, "embedding": [1.0, 0.0]} for i, _ in enumerate(json["input"])]
            return httpx2.Response(200, json={"data": data}, request=request)
        return httpx2.Response(200, json={"output_text": "Indexed."}, request=request)

    monkeypatch.setattr(openai_api.httpx2, "post", fake_post)
    uploaded = rag_client.post(
        "/api/documents", files={"file": ("example.pdf", SAMPLE_PDF.read_bytes(), "application/pdf")}
    )
    document_id = uploaded.json()["id"]

    failed = rag_client.post(f"/api/documents/{document_id}/index")
    assert failed.status_code == 429
    error = next(record for record in caplog.records if record.name == "myprivateai.provider")
    assert error.error_code == "insufficient_quota"
    assert error.endpoint == "embeddings"
    assert rag_client.get("/api/documents").json()[0]["status"] == "index_failed"

    failing["enabled"] = False
    retried = rag_client.post(f"/api/documents/{document_id}/index")
    assert retried.status_code == 200
    assert rag_client.get("/api/documents").json()[0]["status"] == "indexed"


def test_old_index_status_resets_when_active_collection_has_no_vectors(rag_client, monkeypatch):
    uploaded = rag_client.post(
        "/api/documents", files={"file": ("example.pdf", SAMPLE_PDF.read_bytes(), "application/pdf")}
    )
    document_id = uploaded.json()["id"]
    with db_module.database(write=True) as connection:
        connection.execute("UPDATE documents SET status = 'indexed' WHERE id = ?", (document_id,))
    monkeypatch.setattr(service, "get_indexed_document_ids", lambda *_: set())

    result = rag_client.get("/api/documents").json()[0]

    assert result["status"] == "parsed"


def test_chroma_can_open_new_index_from_concurrent_requests(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    monkeypatch.setattr(chroma_vectors, "VECTOR_DIR", tmp_path / "new-index")
    gate = Barrier(4)

    def open_index(_):
        gate.wait(timeout=5)
        return chroma_vectors._collection(COLLECTION_NAME).count()

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(open_index, range(4))) == [0, 0, 0, 0]


def test_documents_preserves_saved_status_when_index_cannot_open(rag_client, monkeypatch):
    import chromadb

    uploaded = rag_client.post(
        "/api/documents", files={"file": ("example.pdf", SAMPLE_PDF.read_bytes(), "application/pdf")},
    ).json()
    customer = rag_client.get("/api/me").json()["customer_id"]
    vector_store._set_document_status(customer, uploaded["id"], "indexed")
    chroma_vectors.VECTOR_DIR.mkdir()

    def fail_to_initialize(**_):
        raise AttributeError("RustBindingsAPI has no bindings")

    monkeypatch.setattr(chromadb, "PersistentClient", fail_to_initialize)
    response = rag_client.get("/api/documents")
    assert response.status_code == 200
    assert response.json()[0]["status"] == "indexed"
    assert rag_client.get("/api/documents").json()[0]["status"] == "indexed"
    query = rag_client.post("/api/search", json={"query": "benefits"})
    assert query.status_code == 503
    assert query.json()["detail"] == "The local vector index is unavailable."
