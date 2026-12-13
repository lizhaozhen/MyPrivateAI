import pytest

from app.core import database as db_module
from app.retrieval import chroma_vectors, postgres_vectors, vector_store
from app.retrieval.chroma_vectors import ChromaVectorIndex
from app.retrieval.postgres_vectors import PostgresVectorIndex
from app.retrieval.vector_index import COLLECTION_NAME


def never_embed():
    raise AssertionError("Searching an empty index must not create a query embedding.")


@pytest.fixture
def local_index(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DATABASE_URL", "")
    monkeypatch.setattr(db_module, "DATABASE_PATH", tmp_path / "library.sqlite3")
    monkeypatch.setattr(chroma_vectors, "VECTOR_DIR", tmp_path / "vectors")
    return ChromaVectorIndex(COLLECTION_NAME)


def test_configuration_selects_the_index(monkeypatch):
    monkeypatch.setattr(db_module, "DATABASE_URL", "")
    assert isinstance(vector_store._index(), ChromaVectorIndex)
    monkeypatch.setattr(db_module, "DATABASE_URL", "postgresql://example.test/db")
    assert isinstance(vector_store._index(), PostgresVectorIndex)


def test_local_index_without_a_folder_is_empty(local_index, new_customer):
    customer, _cookies = new_customer()
    assert local_index.indexed_ids(customer, ["missing"]) == set()
    assert local_index.search(customer, never_embed, 5) == []
    local_index.delete("missing")
    assert not chroma_vectors.VECTOR_DIR.exists()


def test_local_index_skips_embedding_without_customer_vectors(local_index, new_customer):
    customer, _cookies = new_customer()
    chroma_vectors.VECTOR_DIR.mkdir()
    assert local_index.search(customer, never_embed, 5) == []


def test_postgres_index_skips_embedding_without_customer_vectors(monkeypatch):
    monkeypatch.setattr(postgres_vectors, "indexed_ids", lambda _collection, _customer: set())
    assert PostgresVectorIndex(COLLECTION_NAME).search("customer", never_embed, 5) == []
