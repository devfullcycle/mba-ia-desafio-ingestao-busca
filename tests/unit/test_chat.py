import builtins
import io

import chat

STARTUP_FAILURE = "Não foi possível iniciar o chat. Verifique os erros de inicialização."


class FakeChain:
    def __init__(self, answers=None, error_on=None):
        self.answers = answers or {}
        self.error_on = error_on
        self.questions = []

    def __call__(self, question):
        self.questions.append(question)
        if question == self.error_on:
            raise RuntimeError("banco fora do ar")
        return self.answers.get(question, "resposta padrão")


def terminal(stdin):
    """input() as a terminal behaves: the prompt, then the typed line echoed with its Enter."""
    lines = io.StringIO(stdin)

    def fake_input(prompt=""):
        print(prompt, end="")
        line = lines.readline()
        if not line:
            raise EOFError
        print(line, end="")
        return line.rstrip("\n")

    return fake_input


def run(monkeypatch, capsys, stdin, chain):
    monkeypatch.setattr(builtins, "input", terminal(stdin))
    code = chat.main(chain_factory=lambda: chain)
    return code, capsys.readouterr().out


def test_prints_resposta_line(monkeypatch, capsys):
    chain = FakeChain({"Qual o faturamento?": "O faturamento foi de 10 milhões de reais."})
    _, out = run(monkeypatch, capsys, "Qual o faturamento?\n", chain)

    assert "RESPOSTA: O faturamento foi de 10 milhões de reais." in out.splitlines()


def test_shows_prompts(monkeypatch, capsys):
    _, out = run(monkeypatch, capsys, "", FakeChain())

    assert out.startswith("Faça sua pergunta:\n")
    assert "PERGUNTA: " in out


def test_prompts_again_after_answer(monkeypatch, capsys):
    chain = FakeChain({"um": "resposta um", "dois": "resposta dois"})
    _, out = run(monkeypatch, capsys, "um\ndois\n", chain)

    assert chain.questions == ["um", "dois"]
    first, second = out.index("RESPOSTA: resposta um"), out.index("RESPOSTA: resposta dois")
    assert "PERGUNTA: " in out[first:second]


def test_exit_words_and_interrupts_exit_zero(monkeypatch, capsys):
    for word in ("sair", "exit", "quit"):
        chain = FakeChain()
        code, _ = run(monkeypatch, capsys, f"{word}\nnão deve ser perguntada\n", chain)
        assert code == 0
        assert chain.questions == []

    code, _ = run(monkeypatch, capsys, "", FakeChain())  # Ctrl+D / Ctrl+Z: end of input
    assert code == 0

    def ctrl_c(prompt=""):
        raise KeyboardInterrupt

    monkeypatch.setattr(builtins, "input", ctrl_c)
    assert chat.main(chain_factory=lambda: FakeChain()) == 0

    def interrupted_while_answering(question):  # Ctrl+C while the LLM is answering
        raise KeyboardInterrupt

    code, _ = run(monkeypatch, capsys, "pergunta\n", interrupted_while_answering)
    assert code == 0


def test_empty_input_skips_chain(monkeypatch, capsys):
    chain = FakeChain()
    _, out = run(monkeypatch, capsys, "\n   \nde verdade\n", chain)

    assert chain.questions == ["de verdade"]
    assert out.count("PERGUNTA: ") == 4  # two blanks, one question, then end of input


def test_runtime_error_keeps_chat_running(monkeypatch, capsys):
    chain = FakeChain({"depois": "ainda respondo"}, error_on="falha")
    code, out = run(monkeypatch, capsys, "falha\ndepois\n", chain)

    assert code == 0
    assert any(line.startswith("Erro") and "banco fora do ar" in line for line in out.splitlines())
    assert "RESPOSTA: ainda respondo" in out


def test_startup_failure_message(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("pergunta\n"))
    chat.main(chain_factory=lambda: None)

    out = capsys.readouterr().out
    assert out.strip() == STARTUP_FAILURE
