from search import search_prompt


def main():
    try:
        ask = search_prompt()
    except Exception as exc:
        print(f"Não foi possível iniciar o chat: {exc}")
        return

    print("Chat iniciado. Digite 'sair' para encerrar.")
    while True:
        try:
            question = input("\nPERGUNTA: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nChat encerrado.")
            break

        if question.lower() in {"sair", "exit", "quit"}:
            print("Chat encerrado.")
            break
        if not question:
            continue

        try:
            print(f"RESPOSTA: {ask(question)}")
        except Exception as exc:
            print(f"Erro ao processar a pergunta: {exc}")

if __name__ == "__main__":
    main()
