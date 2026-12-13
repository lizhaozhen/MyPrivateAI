"""Run against a disposable PostgreSQL database with the vector extension available."""

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.billing import extraction
from app.core import database as db_module
from app.documents import service
from app.main import app
from app.retrieval import vector_store

SAMPLE_PDF = Path(__file__).parent / "fixtures" / "example.pdf"


class BlobContainer:
    def __init__(self):
        self.objects = {}

    def upload_blob(self, name, stream, *, content_settings):
        assert content_settings.content_type == "application/pdf"
        self.objects[name] = stream.read()

    def download_blob(self, name):
        return SimpleNamespace(readinto=lambda target: target.write(self.objects[name]))

    def delete_blob(self, name):
        del self.objects[name]

    def get_container_properties(self):
        return {}


@pytest.fixture
def cloud_api(monkeypatch):
    database_url = os.getenv("MYPRIVATEAI_TEST_POSTGRES_URL")
    if not database_url:
        pytest.skip("Set MYPRIVATEAI_TEST_POSTGRES_URL to a disposable pgvector database.")
    import psycopg

    from app.documents import azure_storage

    with psycopg.connect(database_url) as connection:
        connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
    monkeypatch.setattr(db_module, "DATABASE_URL", database_url)
    monkeypatch.setattr(service, "PDF_STORAGE", "azure")
    monkeypatch.setattr(vector_store, "create_embeddings", lambda texts: [[1.0, 0.0] for _ in texts])
    blobs = BlobContainer()
    monkeypatch.setattr(azure_storage, "azure_pdf_storage", lambda: azure_storage.AzurePdfStorage(blobs))
    with TestClient(app) as client:
        yield client, blobs


def test_cloud_document_and_billing_round_trip(cloud_api, monkeypatch):
    model_responses = iter([
        {"kind": "credit_card_statement", "currency": "AUD"},
        {"transactions": [{
            "kind": "purchase", "description": "annual premium", "amount_cents": 42000,
            "excerpt": "annual premium is 420 dollars",
        }]},
        {"transactions": []},
    ])
    monkeypatch.setattr(extraction, "generate_json", lambda _: json.dumps(next(model_responses)))
    client, blobs = cloud_api
    assert client.get("/api/ready").json() == {"status": "ready"}
    pdf = SAMPLE_PDF.read_bytes()
    uploaded = client.post("/api/documents", files={"file": ("example.pdf", pdf, "application/pdf")})
    assert uploaded.status_code == 201
    document_id = uploaded.json()["id"]
    name = f"{document_id}.pdf"
    assert blobs.objects[name] == pdf

    analysed = client.post(f"/api/documents/{document_id}/analyze").json()
    assert analysed["document"]["document_type"] == "credit_card_statement"
    assert analysed["analysis_error"] is None
    statement, = client.get("/api/bills/statements").json()
    transaction, = statement["analysis"]["transactions"]
    assert transaction["amount_cents"] == 42000
    assert transaction["source_matched"] is True
    assert transaction["category_overridden"] is False
    settings = client.get("/api/bills/categories").json()
    changed = client.put("/api/bills/categories", json={
        "revision": settings["revision"], "categories": settings["categories"],
    })
    assert changed.json()["revision"] == settings["revision"] + 1

    indexed = client.post(f"/api/documents/{document_id}/index")
    assert indexed.status_code == 200
    assert indexed.json()["indexed_chunks"] == 2
    results = client.post("/api/search", json={"query": "annual premium", "limit": 2}).json()["results"]
    assert results[0]["metadata"]["document_id"] == document_id
    assert results[0]["distance"] == pytest.approx(0)
    assert client.get("/api/documents").json()[0]["status"] == "indexed"

    _verify_other_customer_cannot_read(client, document_id, pdf)

    assert client.delete(f"/api/documents/{document_id}").status_code == 204
    assert name not in blobs.objects
    assert client.get("/api/documents").json() == []
    assert client.get("/api/bills/statements").json() == []
    assert client.post("/api/search", json={"query": "annual premium"}).json() == {"results": []}


def _verify_other_customer_cannot_read(owner, document_id, pdf):
    with TestClient(app) as other:
        uploaded = other.post("/api/documents", files={"file": ("other.pdf", pdf, "application/pdf")})
        assert uploaded.status_code == 201
        assert other.get("/api/bills/statements").json() == []
        assert owner.get("/api/bills/categories").json()["revision"] == 1
        assert other.get("/api/bills/categories").json()["revision"] == 0
        assert other.post("/api/search", json={"query": "annual premium"}).json() == {"results": []}
        assert other.delete(f"/api/documents/{document_id}").status_code == 404
        assert other.delete(f"/api/documents/{uploaded.json()['id']}").status_code == 204
