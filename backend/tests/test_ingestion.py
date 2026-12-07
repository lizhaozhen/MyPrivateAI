import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core import database as db_module
from app.customers.legacy import assign_legacy_data
from app.documents import service
from app.ingestion.chunking import chunk_pages
from app.ingestion.parser import ParsedPage, extract_pages
from app.main import app

SAMPLE_PDF = Path(__file__).parent / "fixtures" / "example.pdf"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(service, "DOCUMENTS_DIR", tmp_path / "documents")
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "myprivateai.sqlite3")
    with TestClient(app) as test_client:
        yield test_client


def test_parser_extracts_text_with_original_page_numbers():
    pages = extract_pages(SAMPLE_PDF)
    assert [page.page_number for page in pages] == [1, 2]
    assert "annual premium is 420 dollars" in pages[0].text
    assert "reported within 30 days" in pages[1].text


def test_chunker_splits_text_and_keeps_page_metadata():
    page = ParsedPage(3, "alpha beta gamma delta epsilon zeta eta theta")
    chunks = chunk_pages([page], chunk_size=16, overlap=5)
    assert len(chunks) > 1
    assert all(chunk.page_number == 3 for chunk in chunks)
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert chunks[0].text.endswith("beta")
    assert chunks[1].text.startswith("beta")


def test_upload_parses_pdf_and_persists_chunks(client):
    response = client.post(
        "/api/documents",
        files={"file": ("example.pdf", SAMPLE_PDF.read_bytes(), "application/pdf")},
    )
    assert response.status_code == 201
    document = response.json()
    assert document["status"] == "parsed"
    assert (service.DOCUMENTS_DIR / f"{document['id']}.pdf").exists()
    with sqlite3.connect(db_module.DATABASE_PATH) as database:
        rows = database.execute(
            "SELECT page_number, text FROM document_chunks WHERE document_id = ?",
            (document["id"],),
        ).fetchall()
    assert {row[0] for row in rows} == {1, 2}
    assert any("annual premium" in row[1] for row in rows)


def test_legacy_document_library_adds_type_column_and_requires_assignment(client, new_customer):
    with sqlite3.connect(db_module.DATABASE_PATH) as database:
        database.execute(
            "CREATE TABLE documents (id TEXT PRIMARY KEY, filename TEXT, "
            "size_bytes INTEGER, status TEXT, created_at TEXT)"
        )
        database.execute(
            "INSERT INTO documents VALUES ('legacy', 'old.pdf', 24, 'parsed', "
            "'2026-11-28T00:00:00Z')"
        )
        database.execute("CREATE TABLE billing_categories (id INTEGER PRIMARY KEY, settings TEXT NOT NULL)")
        database.execute("INSERT INTO billing_categories VALUES (1, ?)", (
            '{"revision":7,"categories":{"others":"Other spending"},"rules":{}}',
        ))
    assert client.get("/api/documents").json() == []
    assert client.get("/api/bills/categories").json()["revision"] == 0
    owner, cookies = new_customer()
    assert assign_legacy_data(owner) == 1
    with TestClient(app, cookies=cookies) as signed_in:
        document, = signed_in.get("/api/documents").json()
        assert signed_in.get("/api/bills/categories").json()["revision"] == 7
    assert document["id"] == "legacy"
    assert document["document_type"] is None
