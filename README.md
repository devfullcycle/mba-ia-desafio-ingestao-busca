# Ingestão e busca semântica com LangChain e PostgreSQL

Projeto do desafio de ingestão de PDF e busca semântica usando Python, LangChain, PostgreSQL e pgVector.

## Pré-requisitos

- Python 3.12 (recomendado para as versões fixadas em `requirements.txt`)
- Docker e Docker Compose
- Uma chave de API da OpenAI ou do Google Gemini

## Configuração

Crie e ative um ambiente virtual:

```bash
python3 -m venv venv
source venv/bin/activate
```

No Windows PowerShell, use:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Copie `.env.example` para `.env` e preencha a chave do provedor escolhido:

```bash
cp .env.example .env
```

Por padrão, o projeto usa OpenAI. Para usar Gemini, altere:

```env
EMBEDDING_PROVIDER=google
LLM_PROVIDER=google
GOOGLE_API_KEY=sua-chave
```

O mesmo provedor e modelo de embeddings deve ser usado na ingestão e na busca. Se trocar o modelo depois de criar a coleção, remova a coleção ou execute uma nova ingestão com:

```env
RESET_COLLECTION=true
```

Depois, volte para `RESET_COLLECTION=false` para evitar apagar a coleção em execuções futuras.

## Execução

Suba o PostgreSQL com pgVector:

```bash
docker compose up -d
```

Execute a ingestão do `document.pdf`:

```bash
python src/ingest.py
```

Inicie o chat no terminal:

```bash
python src/chat.py
```

Digite uma pergunta e use `sair` para encerrar.

## Funcionamento

1. O PDF é carregado com `PyPDFLoader`.
2. O texto é dividido em chunks de 1000 caracteres, com overlap de 150.
3. Cada chunk é convertido em embedding e armazenado no PostgreSQL com pgVector.
4. Cada pergunta é vetorizada e os 10 chunks mais similares são recuperados.
5. A LLM recebe somente os resultados recuperados e deve responder com base no contexto fornecido.

Para perguntas fora do conteúdo do PDF, a resposta esperada é:

```text
Não tenho informações necessárias para responder sua pergunta.
```

## Encerramento

Para parar o banco:

```bash
docker compose down
```

Para remover também os dados persistidos do PostgreSQL:

```bash
docker compose down -v
```
