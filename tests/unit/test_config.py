import pytest

from config import ConfigError, load_settings

ALL = {
    "OPENAI_API_KEY": "sk-test",
    "DATABASE_URL": "postgresql+psycopg://u:p@localhost:5432/rag",
    "PG_VECTOR_COLLECTION_NAME": "chunks",
    "PDF_PATH": "document.pdf",
}


@pytest.fixture
def env(monkeypatch):
    for name in (*ALL, "OPENAI_EMBEDDING_MODEL", "OPENAI_CHAT_MODEL"):
        monkeypatch.delenv(name, raising=False)

    def set_env(**values):
        for name, value in values.items():
            monkeypatch.setenv(name, value)

    return set_env


def test_missing_variable_is_named(env, monkeypatch):
    for missing in ALL:
        env(**ALL)
        monkeypatch.delenv(missing)
        with pytest.raises(ConfigError) as err:
            load_settings()
        assert missing in str(err.value)


def test_empty_value_counts_as_missing(env):
    env(**{**ALL, "DATABASE_URL": ""})
    with pytest.raises(ConfigError) as err:
        load_settings()
    assert "DATABASE_URL" in str(err.value)


def test_all_present_returns_settings(env):
    env(**ALL, OPENAI_EMBEDDING_MODEL="emb-x", OPENAI_CHAT_MODEL="chat-x")
    s = load_settings()
    assert s.openai_api_key == "sk-test"
    assert s.database_url == ALL["DATABASE_URL"]
    assert s.collection_name == "chunks"
    assert s.pdf_path == "document.pdf"
    assert s.embedding_model == "emb-x"
    assert s.chat_model == "chat-x"


def test_model_defaults_when_unset(env):
    env(**ALL)
    s = load_settings()
    assert s.embedding_model == "text-embedding-3-small"
    assert s.chat_model == "gpt-4o-mini"


def test_pdf_path_not_required_when_not_requested(env):
    env(**{k: v for k, v in ALL.items() if k != "PDF_PATH"})
    s = load_settings(require_pdf=False)
    assert s.pdf_path is None
