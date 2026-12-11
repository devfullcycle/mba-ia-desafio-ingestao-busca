import sys

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_postgres import PGVector

from config import load_settings

PROMPT_TEMPLATE = """
CONTEXTO:
{contexto}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta}

RESPONDA A "PERGUNTA DO USUÁRIO"
"""

DIMENSION_HINT = (
    "A dimensão do modelo de embeddings não corresponde à da collection existente. "
    "Apague a collection (ou o volume do banco) e rode `python src/ingest.py` novamente."
)


def build_context(results):
    return "\n\n".join(doc.page_content for doc, _score in results)


def build_prompt(context, question):
    return PROMPT_TEMPLATE.strip("\n").format(contexto=context, pergunta=question)


def _default_store_and_llm():
    settings = load_settings(require_pdf=False)
    embeddings = OpenAIEmbeddings(model=settings.embedding_model, api_key=settings.openai_api_key)
    store = PGVector(
        embeddings=embeddings,
        collection_name=settings.collection_name,
        connection=settings.database_url,
        use_jsonb=True,
    )
    llm = ChatOpenAI(model=settings.chat_model, api_key=settings.openai_api_key, temperature=0)
    return store, llm


def search_prompt(question=None, store=None, llm=None):
    """Return a function that answers a question from the PDF, or None if setup fails."""
    if store is None or llm is None:
        try:
            default_store, default_llm = _default_store_and_llm()
        except Exception as e:
            print(f"Erro de inicialização: {e}", file=sys.stderr)
            return None
        store = store or default_store
        llm = llm or default_llm

    def ask(q):
        try:
            results = store.similarity_search_with_score(q, k=10)
        except Exception as e:
            if "dimension" in str(e).lower():
                raise RuntimeError(DIMENSION_HINT) from e
            raise
        return llm.invoke(build_prompt(build_context(results), q)).content

    if question is not None:
        return ask(question)
    return ask