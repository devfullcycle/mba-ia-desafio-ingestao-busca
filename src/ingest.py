import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import ConfigError, load_settings

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


def split_documents(docs):
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
    return splitter.split_documents(docs)


def build_store(settings):
    embeddings = OpenAIEmbeddings(model=settings.embedding_model, api_key=settings.openai_api_key)
    # pre_delete_collection: each run rebuilds the collection, so re-ingesting never duplicates chunks.
    return PGVector(
        embeddings=embeddings,
        collection_name=settings.collection_name,
        connection=settings.database_url,
        use_jsonb=True,
        pre_delete_collection=True,
    )


def ingest_pdf(store_factory=build_store):
    try:
        settings = load_settings()
    except ConfigError as e:
        print(e, file=sys.stderr)
        sys.exit(1)

    pdf_path = Path(settings.pdf_path)
    if not pdf_path.is_absolute():
        pdf_path = PROJECT_ROOT / pdf_path
    if not pdf_path.is_file():
        print(f"Arquivo PDF não encontrado: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    chunks = split_documents(PyPDFLoader(str(pdf_path)).load())
    store = store_factory(settings)
    store.add_documents(chunks)
    print(f"Ingestão concluída: {len(chunks)} chunks armazenados na collection '{settings.collection_name}'.")
    return len(chunks)


if __name__ == "__main__":
    ingest_pdf()
