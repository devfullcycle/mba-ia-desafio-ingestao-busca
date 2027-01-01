from collections.abc import Callable

from langchain_postgres import PGVector

from config import collection_name, create_embeddings, create_llm, database_url


FALLBACK_ANSWER = "Não tenho informações necessárias para responder sua pergunta."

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

def _build_vector_store() -> PGVector:
    return PGVector(
        embeddings=create_embeddings(),
        collection_name=collection_name(),
        connection=database_url(),
        use_jsonb=True,
    )


def _ask(question: str, vector_store: PGVector, llm) -> str:
    question = question.strip()
    if not question:
        return "Digite uma pergunta."

    results = vector_store.similarity_search_with_score(question, k=10)
    context = "\n\n---\n\n".join(
        document.page_content for document, _score in results
    )
    if not context:
        return FALLBACK_ANSWER

    prompt = PROMPT_TEMPLATE.format(contexto=context, pergunta=question)
    response = llm.invoke(prompt)
    content = response.content if hasattr(response, "content") else str(response)
    return str(content).strip()


def search_prompt(question: str | None = None) -> Callable[[str], str] | str:
    """Cria a função de perguntas ou responde uma pergunta diretamente."""
    vector_store = _build_vector_store()
    llm = create_llm()
    ask = lambda user_question: _ask(user_question, vector_store, llm)
    return ask if question is None else ask(question)
