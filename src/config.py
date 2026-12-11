import os
from dataclasses import dataclass


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    database_url: str
    collection_name: str
    pdf_path: str | None
    embedding_model: str
    chat_model: str


def load_settings(require_pdf=True):
    required = ["OPENAI_API_KEY", "DATABASE_URL", "PG_VECTOR_COLLECTION_NAME"]
    if require_pdf:
        required.append("PDF_PATH")
    for name in required:
        if not os.getenv(name):
            raise ConfigError(f"Variável de ambiente obrigatória ausente: {name}")

    return Settings(
        openai_api_key=os.environ["OPENAI_API_KEY"],
        database_url=os.environ["DATABASE_URL"],
        collection_name=os.environ["PG_VECTOR_COLLECTION_NAME"],
        pdf_path=os.getenv("PDF_PATH") or None,
        embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL") or "text-embedding-3-small",
        chat_model=os.getenv("OPENAI_CHAT_MODEL") or "gpt-4o-mini",
    )
