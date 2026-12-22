# Plataforma Órbita — Gateway, Office e Dev

> **Desafio Técnico (Tech Lead)** — Plataforma corporativa de IA multi-tenant (Vértice).

## Visão Geral

A **Órbita** organiza o acesso corporativo a modelos de IA em um monorepo com **3 componentes desacoplados em runtime** (comunicação exclusiva via contrato HTTP):

- **Órbita Gateway (`src/gateway/`)**: camada única de acesso aos modelos de IA com isolamento multi-tenant, roteamento custo × complexidade, orçamento mensal por equipe (aviso em 80% e bloqueio `HTTP 429` em 100%), trilha de auditoria imutável e mascaramento de PII (CPF e e-mail) antes de enviar o prompt ao modelo.
- **Órbita Office (`src/office/app.py`)**: interface web simples (FastAPI + HTML) para áreas não técnicas (resumo e extração de ações de atas/e-mails corporativos com proteção de PII).
- **Órbita Dev (`src/dev/cli.py`)**: CLI (Typer + Rich) com modo *one-shot* (`review` de `git diff` / PR) e modo interativo (`chat` com slash commands `/diff`, `/budget`, `/audit` e consumo ao vivo).

---

## Mapa dos Entregáveis

| # | Entregável | Localização |
| :-: | :--- | :--- |
| 1 | Especificação antes do código (SDD / OpenSpec) | [openspec/](openspec/) (`specs/` consolidadas + `changes/archive/`) |
| 2 | Código, testes automatizados e evals | [src/](src/), [tests/](tests/), [evals/](evals/) |
| 3 | Fluxos e protótipos (Office e Dev) | [docs/prototypes.md](docs/prototypes.md), [src/office/](src/office/), [src/dev/](src/dev/) |
| 4 | Documento de arquitetura e decisões | [docs/architecture.md](docs/architecture.md) |
| 5 | Roadmap de 12 meses | [docs/roadmap.md](docs/roadmap.md) |
| 6 | Registro de uso de IA e correções | [docs/ai-usage-log.md](docs/ai-usage-log.md) |
| 7 | Instruções para rodar | Este arquivo (`README.md`) |

---

## Pré-requisitos e Instalação

- **Python 3.12+**
- **[uv](https://docs.astral.sh/uv/)** (gerenciador de ambiente e dependências com `uv.lock`)
- *(Opcional, para validar specs)* **Node.js 20+** e `@fission-ai/openspec` (`npm i -g @fission-ai/openspec`)

```bash
# Instalar dependências exatas do lockfile
uv sync
```

---

## Como rodar o Órbita Gateway

```bash
# Subir a API FastAPI localmente (cria e popula o SQLite automaticamente em data/orbita_gateway.db)
uv run uvicorn src.gateway.main:app --reload
```

- **Swagger UI (interativo com botão Authorize):** `http://127.0.0.1:8000/docs`
- **Contrato OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`
- **Health check:** `http://127.0.0.1:8000/health`

### Variáveis de ambiente

| Variável | Padrão | Descrição |
| :--- | :--- | :--- |
| `ORBITA_DB_PATH` | `data/orbita_gateway.db` | Caminho do banco SQLite (use `:memory:` para execução volátil em testes). |

### Tenants e chaves de demonstração (seed automático)

Ao iniciar, o Gateway provisiona dois clientes isolados com dados segregados por `tenant_id`:

| Tenant | `X-API-Key` | Equipes (`team_id`) e orçamento mensal padrão |
| :--- | :--- | :--- |
| `vertice` | `orbita-vertice-key` | `engenharia` ($50), `juridico` ($25), `financeiro` ($20) |
| `acme` | `orbita-acme-key` | `engenharia` ($40), `operacoes` ($15) |

> **Dica no Swagger UI:** clique em **Authorize** no topo de `/docs`, cole `orbita-vertice-key` (ou `orbita-acme-key`) e teste todos os endpoints com um clique.

### Exemplos rápidos via `curl`

```bash
# 1. Inferência simples -> roteada para orbita-fast, com mascaramento automático de CPF e e-mail
curl -s -X POST http://127.0.0.1:8000/v1/completions \
  -H "Content-Type: application/json" \
  -H "X-API-Key: orbita-vertice-key" \
  -d '{
    "team_id": "juridico",
    "user_id": "carla@vertice.com.br",
    "prompt": "Resuma o pedido do cliente CPF 529.982.247-25 (contato maria@cliente.com.br)."
  }'

# 2. Revisão de código -> roteada para orbita-reasoning (custo maior, raciocínio profundo)
curl -s -X POST http://127.0.0.1:8000/v1/completions \
  -H "Content-Type: application/json" \
  -H "X-API-Key: orbita-acme-key" \
  -d '{
    "team_id": "engenharia",
    "user_id": "dev@acme.com",
    "task_type": "code_review",
    "prompt": "diff --git a/auth.py b/auth.py\n+token = input()"
  }'

# 3. Consultar consumo e status do orçamento mensal da equipe (ok | warning | blocked)
curl -s http://127.0.0.1:8000/v1/teams/juridico/budget \
  -H "X-API-Key: orbita-vertice-key"

# 4. Consultar trilha de auditoria (retorna apenas registros do tenant autenticado)
curl -s "http://127.0.0.1:8000/v1/audit?limit=20" \
  -H "X-API-Key: orbita-vertice-key"
```

---

## Como rodar os Protótipos (Office Web e Dev CLI)

Com o **Órbita Gateway** rodando na porta `8000` (`uv run uvicorn src.gateway.main:app --reload --port 8000`):

### Órbita Office (Interface Web)
```bash
# Em outro terminal (porta 8001)
uv run uvicorn src.office.app:app --reload --port 8001
```
Abra `http://127.0.0.1:8001` no navegador, cole uma ata/e-mail (ou anexe um arquivo `.txt`/`.md`) e clique em **Resumir com Órbita Gateway**.

### Órbita Dev (CLI interativa e revisão de `git diff`)
```bash
# Modo interativo (estilo REPL com slash commands /diff, /staged, /budget, /audit, /help, /exit e consumo ao vivo)
uv run python -m src.dev.cli chat --team engenharia --user dev@vertice.com.br

# Modo one-shot (ideal para CI/git hooks): revisar alterações locais (git diff)
uv run python -m src.dev.cli review --team engenharia --user dev@vertice.com.br

# Revisar alterações staged (git diff --staged)
uv run python -m src.dev.cli review --staged --team engenharia --user dev@vertice.com.br

# Ou revisar um arquivo .diff específico
uv run python -m src.dev.cli review --diff-file caminho/do/arquivo.diff --team engenharia --user dev@vertice.com.br
```

> **Variáveis de ambiente opcionais dos protótipos:** `ORBITA_GATEWAY_URL` (padrão `http://127.0.0.1:8000`) e `ORBITA_API_KEY` (padrão `orbita-vertice-key`).

---

## Configuração dos Modelos de IA (Simulados vs. Provedores Reais)

### Por que o MVA usa modelos simulados determinísticos?
Para garantir **execução 100% offline, custo zero, sem necessidade de chaves de API externas** e **testes/evals reproduzíveis**, o Gateway vem configurado com dois provedores simulados em [src/gateway/providers.py](src/gateway/providers.py):

| Modelo | Input / 1k tokens | Output / 1k tokens | Critério de roteamento (`src/gateway/router.py`) |
| :--- | :---: | :---: | :--- |
| `orbita-fast` | `$0.0005` | `$0.0015` | Padrão para prompts curtos (`< 400` chars) e baixa complexidade |
| `orbita-reasoning` | `$0.0050` | `$0.0150` | `task_type` complexo (`code_review`, `architecture`, `root_cause`, `contract_analysis`), sinais no texto (`diff --git`, `Traceback`, análise crítica/arquitetura) ou prompt `>= 400` chars |

### Como plugar provedores reais (OpenAI, Anthropic, Vertex AI / Gemini)
O Gateway depende apenas do contrato `ModelProvider` (Python `Protocol`) em [src/gateway/providers.py](src/gateway/providers.py):

```python
class ModelProvider(Protocol):
    model_name: ModelName
    def generate(self, prompt: str, task_type: str | None = None) -> ProviderResult: ...
```

Para trocar qualquer modelo simulado por um LLM real sem alterar roteamento, PII, orçamento ou auditoria:
1. Implemente uma classe compatível com `ModelProvider` (ex.: `GeminiProvider` ou `OpenAIProvider`) lendo a chave da API via variável de ambiente (ex.: `GEMINI_API_KEY` ou `OPENAI_API_KEY`).
2. Registre a instância no `ProviderRegistry` em [src/gateway/providers.py](src/gateway/providers.py) mapeando `"orbita-fast"` (ex.: `gemini-2.5-flash` / `gpt-4o-mini`) e `"orbita-reasoning"` (ex.: `gemini-2.5-pro` / `o3`).
3. Ajuste a tabela `DEFAULT_MODEL_PRICING` em [src/gateway/config.py](src/gateway/config.py) com o preço vigente de cada provedor.

---

## Testes, Evals, Lint e Validação SDD (OpenSpec)

```bash
# Rodar toda a suíte de testes automatizados (45 testes)
uv run pytest -v

# Rodar a suíte de evals de qualidade, roteamento e zero-leak de PII (12 casos)
uv run python -m evals.run_evals

# (Opcional) Exportar relatório de evals em JSON
uv run python -m evals.run_evals --json-out data/eval_report.json

# Verificar qualidade e estilo de código (Ruff)
uv run ruff check src tests evals

# Listar especificações consolidadas (OpenSpec)
openspec list --specs

# Validar specs/changes ativas
openspec validate
```
