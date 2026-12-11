import sys

from dotenv import load_dotenv

from search import search_prompt

load_dotenv()

EXIT_WORDS = {"sair", "exit", "quit"}


def main(chain_factory=search_prompt):
    chain = chain_factory()

    if not chain:
        print("Não foi possível iniciar o chat. Verifique os erros de inicialização.")
        return 1

    print("Faça sua pergunta:")
    while True:
        try:
            question = input("PERGUNTA: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not question:
            continue
        if question.lower() in EXIT_WORDS:
            return 0

        try:
            answer = chain(question)
        except KeyboardInterrupt:
            print()
            return 0
        except Exception as e:
            print(f"Erro ao responder a pergunta: {e}")
            continue

        print(f"RESPOSTA: {answer}")
        print()


if __name__ == "__main__":
    sys.exit(main())
