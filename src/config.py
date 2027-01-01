import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

load_dotenv()

DEFAULT_DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/rag"
DEFAULT_COLLECTION_NAME = "pdf_documents"
DEFAULT_PDF_PATH = "document.pdf"


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    if value is None:
        return None
    value = value.strip().strip("'\"")
    return value or None


def database_url() -> str:
    return _env("DATABASE_URL", DEFAULT_DATABASE_URL) or DEFAULT_DATABASE_URL


def collection_name() -> str:
    return _env("PG_VECTOR_COLLECTION_NAME", DEFAULT_COLLECTION_NAME) or DEFAULT_COLLECTION_NAME


def pdf_path() -> Path:
    path = Path(_env("PDF_PATH", DEFAULT_PDF_PATH) or DEFAULT_PDF_PATH)
    return path if path.is_absolute() else Path.cwd() / path


def embedding_provider() -> str:
    return (_env("EMBEDDING_PROVIDER", "openai") or "openai").lower()


def llm_provider() -> str:
    return (_env("LLM_PROVIDER", embedding_provider()) or embedding_provider()).lower()


def create_embeddings():
    provider = embedding_provider()

    if provider == "openai":
        return OpenAIEmbeddings(
            model=_env("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
            or "text-embedding-3-small"
        )

    if provider == "google":
        return GoogleGenerativeAIEmbeddings(
            model=_env("GOOGLE_EMBEDDING_MODEL", "gemini-embedding-001")
            or "gemini-embedding-001"
        )

    raise ValueError(
        f"EMBEDDING_PROVIDER inválido: {provider}. Use 'openai' ou 'google'."
    )


def create_llm():
    provider = llm_provider()

    if provider == "openai":
        return ChatOpenAI(
            model=_env("OPENAI_CHAT_MODEL", "gpt-4o-mini") or "gpt-4o-mini",
            temperature=0,
        )

    if provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=_env("GOOGLE_CHAT_MODEL", "gemini-2.0-flash")
            or "gemini-2.0-flash",
            temperature=0,
        )

    raise ValueError(f"LLM_PROVIDER inválido: {provider}. Use 'openai' ou 'google'.")

