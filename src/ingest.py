import os

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import collection_name, create_embeddings, database_url, pdf_path

load_dotenv()


def ingest_pdf() -> int:
    source = pdf_path()
    if not source.exists():
        raise FileNotFoundError(f"PDF não encontrado: {source}")

    pages = PyPDFLoader(str(source)).load()
    if not pages:
        raise ValueError("O PDF não contém páginas legíveis.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        length_function=len,
    )
    documents = splitter.split_documents(pages)
    if not documents:
        raise ValueError("Não foi possível gerar chunks a partir do PDF.")

    embeddings = create_embeddings()
    vector_store = PGVector(
        embeddings=embeddings,
        collection_name=collection_name(),
        connection=database_url(),
        use_jsonb=True,
    )

    if os.getenv("RESET_COLLECTION", "false").lower() == "true":
        vector_store.delete_collection()
        vector_store = PGVector(
            embeddings=embeddings,
            collection_name=collection_name(),
            connection=database_url(),
            use_jsonb=True,
        )

    vector_store.add_documents(documents)
    print(
        f"Ingestão concluída: {len(documents)} chunks salvos "
        f"na coleção '{collection_name()}'."
    )
    return len(documents)


if __name__ == "__main__":
    try:
        ingest_pdf()
    except Exception as exc:
        print(f"Erro na ingestão: {exc}")
        raise SystemExit(1) from exc
