# Ingestão e Busca Semântica com LangChain e Postgres

## Como executar

Este projeto lê o `document.pdf`, guarda os trechos do documento como vetores no PostgreSQL com pgVector e abre um chat no terminal que responde perguntas usando **apenas** o conteúdo do PDF. Perguntas fora do documento recebem a resposta "Não tenho informações necessárias para responder sua pergunta."

### Pré-requisitos

- **Python 3.12.** As versões fixadas no `requirements.txt` foram testadas no 3.12 e não instalam no 3.15. Confira com `python --version`.
- **Docker Desktop** instalado e aberto (o banco roda em um container).
- **Uma API Key da OpenAI com créditos.** A API é cobrada à parte da assinatura do ChatGPT. Para criar a chave: acesse [platform.openai.com](https://platform.openai.com), adicione créditos em *Settings → Billing* e gere a chave em *API keys → Create new secret key*. Ingerir o PDF e fazer algumas dezenas de perguntas custa poucos centavos de dólar.

### 1. Clonar o repositório

```
git clone <url-do-seu-fork>
cd mba-ia-desafio-ingestao-busca
```

### 2. Criar e ativar o ambiente virtual

```
python -m venv venv
```

Ative o ambiente:

| Sistema | Comando |
| --- | --- |
| Windows (PowerShell) | `venv\Scripts\Activate.ps1` |
| Windows (cmd) | `venv\Scripts\activate.bat` |
| Windows (Git Bash) | `source venv/Scripts/activate` |
| Linux / macOS | `source venv/bin/activate` |

O terminal passa a mostrar `(venv)` no início da linha. Se o PowerShell bloquear o script de ativação, rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente de novo.

### 3. Instalar as dependências

```
pip install -r requirements.txt
```

### 4. Configurar as variáveis de ambiente

Crie o arquivo `.env` a partir do modelo:

```
cp .env.example .env
```

(No PowerShell: `Copy-Item .env.example .env`.) O nome precisa ser exatamente `.env`: uma cópia feita pelo Explorador de Arquivos do Windows ganha o nome `.env - Copia.example`, que o programa não lê e que o Git não ignora.

Abra o `.env` e preencha a sua chave em `OPENAI_API_KEY`. Os demais valores já funcionam com o banco do `docker-compose.yml`:

| Variável | Valor padrão | Para que serve |
| --- | --- | --- |
| `OPENAI_API_KEY` | (vazio, obrigatório) | Chave da API da OpenAI |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Modelo que transforma texto em vetores |
| `OPENAI_CHAT_MODEL` | `gpt-4o-mini` | Modelo que escreve as respostas |
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/rag` | Conexão com o Postgres do Docker |
| `PG_VECTOR_COLLECTION_NAME` | `document_chunks` | Nome da collection onde os vetores ficam |
| `PDF_PATH` | `document.pdf` | PDF a ingerir (caminho relativo à raiz do projeto) |

O `.env` está no `.gitignore`: a sua chave não vai para o repositório. Nunca a coloque no `.env.example`.

### 5. Subir o banco de dados

```
docker compose up -d
```

Confira com `docker compose ps`: o serviço `postgres` deve aparecer como `healthy`. O serviço `bootstrap_vector_ext` cria a extensão `vector` e encerra sozinho, por isso aparece como `Exited (0)`.

### 6. Ingerir o PDF

```
python src/ingest.py
```

Saída esperada:

```
Ingestão concluída: 67 chunks armazenados na collection 'document_chunks'.
```

O PDF é dividido em trechos de 1000 caracteres com sobreposição de 150. Cada execução apaga e recria a collection, então rodar de novo não duplica os trechos. Na primeira execução a biblioteca também imprime `Collection not found`: é só um aviso, não um erro.

### 7. Conversar com o chat

```
python src/chat.py
```

Digite a pergunta depois de `PERGUNTA:` e tecle Enter:

```
Faça sua pergunta:
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento da Empresa SuperTechIABrazil é R$ 10.000.000,00.

PERGUNTA: Quantos clientes temos em 2024?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

Para sair, digite `sair`, `exit` ou `quit`, ou pressione Ctrl+C. Uma linha vazia é ignorada.

### Testes

Os testes não chamam a API da OpenAI: usam embeddings e LLM falsos, então não têm custo.

```
pytest tests/unit
```

Os testes de integração usam o Postgres do Docker (passo 5) e criam uma collection própria, que apagam no final:

```
pytest tests/integration
```

Para rodar tudo de uma vez: `pytest`.

### Solução de problemas

| Sintoma | Causa e solução |
| --- | --- |
| `pip install` falha com `No matching distribution found` | Python diferente do 3.12. Apague a pasta `venv`, instale o Python 3.12 e refaça os passos 2 e 3. |
| `Variável de ambiente obrigatória ausente: OPENAI_API_KEY` | O `.env` não existe na raiz do projeto, tem outro nome, ou a variável está vazia. Veja o passo 4. |
| `Não foi possível iniciar o chat. Verifique os erros de inicialização.` | O banco não está no ar ou o `.env` está incompleto. Leia a linha `Erro de inicialização` acima dela, confira o Docker com `docker compose ps` e o `.env`. |
| Erro de conexão em `localhost:5432` | O Docker Desktop está fechado ou o container não subiu. Abra o Docker Desktop e rode `docker compose up -d`. |
| `Error code: 401` ou `429` da OpenAI | Chave inválida (401) ou sem créditos (429). Gere outra chave ou adicione créditos. |
| Erro sobre a dimensão dos vetores após trocar `OPENAI_EMBEDDING_MODEL` | A collection foi criada com outro modelo. Rode `python src/ingest.py` de novo, que recria a collection, ou apague o volume do banco com `docker compose down -v` e refaça os passos 5 e 6. |
| Acentos aparecem como `�` no Windows | O terminal não está em UTF-8. Rode `chcp 65001` no cmd, ou defina `PYTHONIOENCODING=utf-8`. |

### Estrutura do projeto

```
├── docker-compose.yml        # Postgres 17 com pgVector
├── requirements.txt          # Dependências (versões fixadas)
├── .env.example              # Modelo das variáveis de ambiente
├── pytest.ini                # Configuração dos testes
├── document.pdf              # PDF ingerido
├── src/
│   ├── config.py             # Lê e valida as variáveis de ambiente
│   ├── ingest.py             # Divide o PDF e grava os vetores no Postgres
│   ├── search.py             # Busca os 10 trechos mais próximos e monta o prompt
│   └── chat.py               # Chat no terminal
└── tests/
    ├── unit/                 # Sem banco e sem API
    └── integration/          # Com o Postgres do Docker, sem API
```

---

O enunciado original do desafio segue abaixo.

## Objetivo

Você deve entregar um software capaz de:

- Ingestão: Ler um arquivo PDF e salvar suas informações em um banco de dados PostgreSQL com extensão pgVector.
- Busca: Permitir que o usuário faça perguntas via linha de comando (CLI) e receba respostas baseadas apenas no conteúdo do PDF.

## Exemplo no CLI

Faça sua pergunta:

```
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.

---

Perguntas fora do contexto:

PERGUNTA: Quantos clientes temos em 2024?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

## Tecnologias obrigatórias

- Linguagem: Python
- Framework: LangChain
- Banco de dados: PostgreSQL + pgVector
- Execução do banco de dados: Docker & Docker Compose (docker-compose fornecido no repositório de exemplo)

## Pacotes recomendados

- Split: `from langchain_text_splitters import RecursiveCharacterTextSplitter`
- Embeddings (OpenAI): `from langchain_openai import OpenAIEmbeddings`
- Embeddings (Gemini): `from langchain_google_genai import GoogleGenerativeAIEmbeddings`
- PDF: `from langchain_community.document_loaders import PyPDFLoader`
- Ingestão: `from langchain_postgres import PGVector`
- Busca: `similarity_search_with_score(query, k=10)`

## OpenAI

- Crie uma API Key da OpenAI.
- Você vai precisar de um modelo de embeddings e de um modelo de LLM para responder. Consulte a documentação oficial da OpenAI para ver os modelos disponíveis.

## Gemini

- Crie uma API Key da Google.
- Você vai precisar de um modelo de embeddings e de um modelo de LLM para responder. Consulte a documentação oficial do Google para ver os modelos disponíveis.

Os limites de requisições gratuitas dos modelos podem mudar com frequência. Para informações atualizadas, consulte a documentação oficial do Google.

## Escolha dos modelos

Este desafio não fixa modelos. Nomes e versões mudam com frequência e alguns são descontinuados, então faz parte do desafio consultar a documentação oficial do provedor que você escolher, ver quais modelos estão disponíveis no momento e selecionar os que atendem ao objetivo. Para o volume deste desafio, os modelos mais leves e baratos de cada provedor são suficientes.

Atenção: modelos de embedding diferentes geram vetores com dimensões diferentes. A tabela de vetores é criada na primeira ingestão, já com a dimensão do modelo que você escolheu. Se você trocar de modelo de embeddings depois disso, a ingestão passa a falhar por incompatibilidade de dimensão. Nesse caso é responsabilidade sua apagar a collection existente (ou o volume do banco) e refazer a ingestão do zero com o novo modelo.

## Requisitos

### 1. Ingestão do PDF

- O PDF deve ser dividido em chunks de 1000 caracteres com overlap de 150.
- Cada chunk deve ser convertido em embedding.
- Os vetores devem ser armazenados no banco de dados PostgreSQL com pgVector.

### 2. Consulta via CLI

Criar um script Python para simular um chat no terminal.

Passos ao receber uma pergunta:

- Vetorizar a pergunta.
- Buscar os 10 resultados mais relevantes (k=10) no banco vetorial.
- Montar o prompt e chamar a LLM.
- Retornar a resposta ao usuário.

Prompt a ser utilizado:

```
CONTEXTO:
{resultados concatenados do banco de dados}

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
{pergunta do usuário}

RESPONDA A "PERGUNTA DO USUÁRIO"
```

## Estrutura obrigatória do projeto

Faça um fork do repositório para utilizar a estrutura abaixo: https://github.com/devfullcycle/mba-ia-desafio-ingestao-busca

```
├── docker-compose.yml
├── requirements.txt      # Dependências
├── .env.example          # Template das variáveis de ambiente
├── src/
│   ├── ingest.py         # Script de ingestão do PDF
│   ├── search.py         # Script de busca
│   ├── chat.py           # CLI para interação com usuário
├── document.pdf          # PDF para ingestão
└── README.md             # Instruções de execução
```

## VirtualEnv para Python

Crie e ative um ambiente virtual antes de instalar dependências:

```
python3 -m venv venv
source venv/bin/activate
```

## Ordem de execução

1. Subir o banco de dados:

```
docker compose up -d
```

2. Executar ingestão do PDF:

```
python src/ingest.py
```

3. Rodar o chat:

```
python src/chat.py
```

## Entregável

Repositório público no GitHub contendo todo o código-fonte e README com instruções claras de execução do projeto.
