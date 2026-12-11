import os
import random
import string
from pathlib import Path

import pytest
from langchain_core.documents import Document

import ingest

PDF = str(Path(__file__).resolve().parents[2] / "document.pdf")


class FakeStore:
    def __init__(self):
        self.docs = []

    def add_documents(self, docs):
        self.docs.extend(docs)


@pytest.fixture
def env(monkeypatch):
    values = {
        "OPENAI_API_KEY": "sk-test",
        "DATABASE_URL": "postgresql+psycopg://u:p@localhost:5432/rag",
        "PG_VECTOR_COLLECTION_NAME": "chunks",
        "PDF_PATH": PDF,
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    return monkeypatch


def test_splits_into_1000_char_chunks_with_150_overlap():
    text = " ".join(f"palavra{i:05d}" for i in range(2000))  # ~26k chars
    chunks = ingest.split_documents([Document(page_content=text)])

    assert len(chunks) > 1
    assert all(len(c.page_content) <= 1000 for c in chunks)
    assert max(len(c.page_content) for c in chunks) > 900
    for a, b in zip(chunks, chunks[1:]):
        a, b = a.page_content, b.page_content
        overlap = max(k for k in range(0, 151) if a.endswith(b[:k]))
        assert 0 < overlap <= 150
        assert overlap >= 100  # 150 requested, trimmed only to a word boundary

    # Without separators the splitter cannot snap to a boundary: exact 1000 / 150.
    rng = random.Random(42)
    unbroken = "".join(rng.choice(string.ascii_letters) for _ in range(2600))
    chunks = [c.page_content for c in ingest.split_documents([Document(page_content=unbroken)])]

    assert [len(c) for c in chunks[:-1]] == [1000] * (len(chunks) - 1)
    for a, b in zip(chunks, chunks[1:]):
        assert b[:150] == a[-150:]
        assert b[:151] != a[-151:]


def test_prints_number_of_chunks_stored(env, capsys):
    store = FakeStore()
    count = ingest.ingest_pdf(store_factory=lambda settings: store)

    assert count == len(store.docs) > 0
    assert all(len(d.page_content) <= 1000 for d in store.docs)
    assert f"{count} chunks" in capsys.readouterr().out


def test_missing_pdf_exits_nonzero_without_touching_store(env, capsys):
    missing = str(Path(PDF).with_name("nao-existe.pdf"))
    env.setenv("PDF_PATH", missing)
    calls = []

    with pytest.raises(SystemExit) as exit_info:
        ingest.ingest_pdf(store_factory=lambda settings: calls.append(settings))

    assert exit_info.value.code != 0
    assert calls == []
    assert missing in capsys.readouterr().err


def test_missing_env_exits_nonzero_naming_variable(env, capsys):
    env.delenv("OPENAI_API_KEY")
    calls = []

    with pytest.raises(SystemExit) as exit_info:
        ingest.ingest_pdf(store_factory=lambda settings: calls.append(settings))

    assert exit_info.value.code != 0
    assert calls == []
    assert "OPENAI_API_KEY" in capsys.readouterr().err


def test_empty_required_variable_exits_nonzero_naming_it(env, capsys):
    required = ("OPENAI_API_KEY", "DATABASE_URL", "PG_VECTOR_COLLECTION_NAME", "PDF_PATH")
    original = {name: os.environ[name] for name in required}
    for name in required:
        env.setenv(name, "")
        calls = []

        with pytest.raises(SystemExit) as exit_info:
            ingest.ingest_pdf(store_factory=lambda settings: calls.append(settings))

        assert exit_info.value.code != 0
        assert calls == []
        assert name in capsys.readouterr().err
        env.setenv(name, original[name])
