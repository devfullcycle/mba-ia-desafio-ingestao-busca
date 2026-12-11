"""Runs against the Postgres from docker-compose.yml (`docker compose up -d`), with fake embeddings."""
from pathlib import Path

import pytest
import sqlalchemy
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.messages import AIMessage
from langchain_postgres import PGVector

import ingest
import search

pytestmark = pytest.mark.integration

DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/rag"
COLLECTION = "rag_cli_integration_test"
PDF = str(Path(__file__).resolve().parents[2] / "document.pdf")


def fake_embeddings(**kwargs):
    return DeterministicFakeEmbedding(size=64)


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("DATABASE_URL", DATABASE_URL)
    monkeypatch.setenv("PG_VECTOR_COLLECTION_NAME", COLLECTION)
    monkeypatch.setenv("PDF_PATH", PDF)
    monkeypatch.setattr(ingest, "OpenAIEmbeddings", fake_embeddings)
    monkeypatch.setattr(search, "OpenAIEmbeddings", fake_embeddings)
    yield
    PGVector(fake_embeddings(), connection=DATABASE_URL, collection_name=COLLECTION).delete_collection()


def stored_rows():
    engine = sqlalchemy.create_engine(DATABASE_URL)
    with engine.connect() as conn:
        return conn.execute(
            sqlalchemy.text(
                "SELECT count(*) FROM langchain_pg_embedding e "
                "JOIN langchain_pg_collection c ON e.collection_id = c.uuid WHERE c.name = :name"
            ),
            {"name": COLLECTION},
        ).scalar_one()


def test_ingest_stores_one_row_per_chunk(env):
    count = ingest.ingest_pdf()

    assert count > 10
    assert stored_rows() == count


def test_second_ingest_keeps_same_row_count(env):
    first = ingest.ingest_pdf()
    ingest.ingest_pdf()

    assert stored_rows() == first


def test_search_returns_10_chunks_from_the_database(env, monkeypatch):
    ingest.ingest_pdf()
    returned = []
    original = PGVector.similarity_search_with_score

    def spy(self, query, k=4, **kwargs):
        results = original(self, query, k=k, **kwargs)
        returned.append(results)
        return results

    monkeypatch.setattr(PGVector, "similarity_search_with_score", spy)

    class FakeLLM:
        def invoke(self, prompt):
            self.prompt = prompt
            return AIMessage(content="ok")

    llm = FakeLLM()
    ask = search.search_prompt(llm=llm)
    ask("Qual o faturamento da Empresa SuperTechIABrazil?")

    assert len(returned[0]) == 10
    for doc, _score in returned[0]:
        assert doc.page_content in llm.prompt
