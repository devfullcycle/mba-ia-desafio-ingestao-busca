import re
from pathlib import Path

import pytest
from langchain_core.documents import Document
from langchain_core.messages import AIMessage

from search import search_prompt

README = Path(__file__).resolve().parents[2] / "README.md"


class FakeStore:
    def __init__(self, texts=None, error=None):
        self.texts = texts if texts is not None else [f"trecho {i}" for i in range(10)]
        self.error = error
        self.calls = []

    def similarity_search_with_score(self, query, k=4):
        self.calls.append((query, k))
        if self.error:
            raise self.error
        return [(Document(page_content=t), 0.1 * i) for i, t in enumerate(self.texts)][:k]


class FakeLLM:
    def __init__(self, reply="resposta"):
        self.reply = reply
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return AIMessage(content=self.reply)


def readme_prompt():
    text = README.read_text(encoding="utf-8").replace("\r\n", "\n")
    return re.search(r"Prompt a ser utilizado:\n\n```\n(.*?)\n```", text, re.S).group(1)


def test_retrieves_top_10_chunks():
    store = FakeStore()
    ask = search_prompt(store=store, llm=FakeLLM())

    ask("Qual o faturamento?")

    assert store.calls == [("Qual o faturamento?", 10)]


def test_prompt_matches_readme_template_exactly():
    store, llm = FakeStore(texts=["primeiro trecho", "segundo trecho"]), FakeLLM("10 milhões")
    ask = search_prompt(store=store, llm=llm)

    answer = ask("Qual o faturamento da Empresa SuperTechIABrazil?")

    expected = (
        readme_prompt()
        .replace("{resultados concatenados do banco de dados}", "primeiro trecho\n\nsegundo trecho")
        .replace("{pergunta do usuário}", "Qual o faturamento da Empresa SuperTechIABrazil?")
    )
    assert llm.prompts == [expected]
    assert answer == "10 milhões"


def test_dimension_mismatch_hint():
    store = FakeStore(error=Exception("expected 1536 dimensions, not 768"))
    ask = search_prompt(store=store, llm=FakeLLM())

    with pytest.raises(RuntimeError) as err:
        ask("pergunta")

    message = str(err.value)
    assert "Apague a collection" in message
    assert "python src/ingest.py" in message


def test_fewer_than_10_chunks_build_prompt():
    llm = FakeLLM()
    ask = search_prompt(store=FakeStore(texts=["a", "b", "c"]), llm=llm)

    ask("pergunta")

    assert "CONTEXTO:\na\n\nb\n\nc\n\nREGRAS:" in llm.prompts[0]
