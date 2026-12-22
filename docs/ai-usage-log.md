# Registro de Uso de IA — Plataforma Órbita

Este documento registra como ferramentas de IA foram utilizadas durante o desenvolvimento da Plataforma Órbita, seguindo disciplina de **Spec-Driven Development (SDD)** com OpenSpec, incluindo **decisões humanas e correções feitas nas saídas da IA**.

## Premissas de uso
- Toda feature começa com especificação revisada pelo Tech Lead (`openspec/changes/`) antes de gerar código.
- Nenhum código gerado é aceito sem revisão e testes automatizados (`pytest`).
- O registro é atualizado continuamente a cada ciclo de trabalho.

---

## Diário de Sessões

### Dia 1 — Setup, SDD e Especificação Inicial (`01-gateway-core`)
- **Ferramenta / Assistente:** Antigravity CLI
- **O que foi feito com apoio de IA:**
  - Definição da estrutura do repositório mapeando os 7 entregáveis.
  - Configuração do OpenSpec (`openspec/config.yaml`) com invariantes arquiteturais.
  - Redação inicial da change `01-gateway-core` (`proposal.md`, specs de `tenant-isolation` e `model-routing`, `design.md` e `tasks.md`).
- **Decisões humanas / Ajustes feitos:**
  - Definição da stack enxuta (Python/FastAPI + SQLite + pytest + Typer/Rich) para eliminar fricção de setup na avaliação.
  - Compressão do cronograma de desenvolvimento para 4 dias, reservando 3 dias para revisão, evals, documentação fina e ensaio da apresentação de 20 minutos.
- **Erros / Correções necessárias:**
  - Na primeira geração de `src/gateway/auth.py` e `src/gateway/main.py`, a IA usou `Depends(...)` como valor padrão de parâmetro (padrão antigo do FastAPI), disparando 5 alertas `B008` no `ruff`. Corrigido para `Annotated[..., Depends(...)]` e `Annotated[..., Header(...)]`.
  - Adicionado `asyncio_default_fixture_loop_scope = "function"` no `pyproject.toml` para eliminar warning de depreciação do `pytest-asyncio`.

### Dia 2 — OpenAPI/Swagger (`01b-gateway-openapi`) e Governança (`02-gateway-governance`)
- **Ferramenta / Assistente:** Antigravity CLI
- **O que foi feito com apoio de IA:**
  - Change `01b-gateway-openapi`: configuração de `APIKeyHeader` (botão Authorize no Swagger UI), tags, exemplos prontos de payload e testes de contrato OpenAPI.
  - Change `02-gateway-governance`: mascaramento de PII (CPF com validação de dígitos verificadores + e-mail), orçamento mensal por equipe (aviso em 80% + bloqueio HTTP `429` em 100%) e trilha de auditoria imutável (`GET /v1/audit` e `GET /v1/teams/{team_id}/budget`).
- **Decisões humanas / Ajustes feitos:**
  - Aplicado SDD pragmático para `StarletteDeprecationWarning`: corrigido via commit `chore(tests):` sem poluir `openspec/specs/` com detalhes de tooling.
  - Antecipada a change `01b-gateway-openapi` antes de `02-gateway-governance` para que os novos endpoints já nasçam com documentação interativa e autenticação no Swagger.
- **Erros / Correções necessárias:**
  - Primeira tentativa de filtrar `StarletteDeprecationWarning` usou `:DeprecationWarning` no `pyproject.toml` e não silenciou o aviso; ajustado para `:Warning` após validação real no `pytest`.
  - Na primeira implementação do cabeçalho `X-Orbita-Budget-Warning`, a IA enviou a mensagem em português com acentuação (`Atenção`, `orçamento`) dentro do header HTTP, causando `UnicodeDecodeError` no `starlette.testclient` (headers HTTP devem ser ASCII). Corrigido separando a mensagem amigável em pt-BR no JSON (`budget_warning`) de um valor estruturado ASCII-safe no header (`team=...; utilization_pct=...`).

### Dia 3 — Protótipos Office Web e Dev CLI (`03-prototypes-office-dev`)
- **Ferramenta / Assistente:** Antigravity CLI
- **O que foi feito com apoio de IA:**
  - Revisão de coerência da spec (`openspec-update-change`) após alteração humana no `proposal.md` migrando o Órbita Office de CLI para interface web (`src/office/app.py`).
  - Documentação dos fluxos ponta a ponta (Mermaid + justificativa de 1 linha) em `docs/prototypes.md`.
  - Implementação desacoplada (zero imports de `src.gateway.*`) de `src/office/app.py` (FastAPI + HTML + upload de arquivo) e `src/dev/cli.py` (Typer + Rich integrado ao `git diff`), com 10 novos testes em `tests/prototypes/`.
- **Decisões humanas / Ajustes feitos:**
  - Mudança intencional do Órbita Office de CLI para interface web simples (`src/office/app.py` na porta `8001`) para refletir melhor a persona não técnica na demonstração.
  - Escolha do Órbita Dev como CLI *one-shot* (CI/hook-friendly) em vez de REPL interativo.
- **Erros / Correções necessárias:**
  - Dependência `python-multipart` não estava instalada para suportar `Form` e `UploadFile` no FastAPI; detectada antes da implementação e adicionada via `uv add python-multipart`.
  - Na primeira versão de `src/dev/cli.py`, o `typer.Typer()` com apenas um `@app.command("review")` colapsou o subcomando para o root CLI, fazendo os 3 testes do `CliRunner` falharem com `exit_code == 2`. Corrigido adicionando `@app.callback()` explícito para preservar `review` como subcomando.

### Dia 4 — Suíte de Evals (`04-evals-suite`)
- **Ferramenta / Assistente:** Antigravity CLI
- **O que foi feito com apoio de IA:**
  - Especificação (`04-evals-suite`), dataset versionado (`evals/cases.json` com 12 casos em 4 categorias: `routing`, `pii_safety`, `office_quality`, `dev_quality`) e runner CLI determinístico (`evals/run_evals.py`) com spy de zero-leak de PII no `ModelProvider` e relatório Rich.
  - Integração dos evals como *quality gate* no `pytest` (`tests/evals/test_eval_suite.py`).
- **Decisões humanas / Ajustes feitos:**
  - Optado por avaliadores determinísticos offline (rubricas estruturais + zero-leak) no MVA para rodar em `< 2s` no CI sem custo/flakiness, deixando LLM-as-a-Judge documentado como evolução de produção na arquitetura e roadmap.

### Etapa Final — Arquitetura, Roadmap e Revisão de Entrega
- **Ferramenta / Assistente:** Antigravity CLI
- **O que foi feito com apoio de IA:**
  - Redação estruturada de `docs/architecture.md` (diagrama Mermaid da plataforma completa, matriz de trade-offs/ADRs e tabela MVA vs. 20 clientes com sinais objetivos de gatilho) e `docs/roadmap.md` (4 fases de 12 meses + gatilhos de reordenação).
  - Estruturação do roteiro cronometrado de 20 minutos em `docs/presentation-script.md` e checagem final dos 7 entregáveis (`pytest`, `evals`, `ruff`, `openspec`).
- **Decisões humanas / Ajustes feitos:**
  - Garantia de consistência total entre o que foi realmente implementado no código (SQLite + chave composta, `SUM(cost_usd)`, `APIKeyHeader`, Office Web, Dev CLI) e o que foi documentado como MVA vs. evolução para 20 clientes.

### Polimento — Modo Interativo do Órbita Dev (`05-dev-interactive-cli`)
- **Ferramenta / Assistente:** Antigravity CLI
- **O que foi feito com apoio de IA:**
  - Change `05-dev-interactive-cli` adicionando o subcomando interativo `chat` em `src/dev/cli.py` com slash commands (`/diff`, `/staged`, `/budget`, `/audit`, `/help`, `/exit`) e métricas de consumo por turno, por sessão e orçamento mensal da equipe.
- **Erros / Correções necessárias:**
  - No primeiro layout, a linha de métricas (modelo, tokens, custo, sessão e PII) foi colocada no `subtitle` do `rich.panel.Panel` e acabou truncada em terminais de 80 colunas (pego imediatamente pelo teste do `CliRunner`). Movida para o rodapé interno do painel para garantir legibilidade total em qualquer largura de terminal.

---

## Síntese: O que funcionou bem vs. o que exigiu correção humana

1. **Onde a IA gerou mais alavancagem:**
   - Aceleração do ciclo SDD (estruturar specs OpenSpec verificáveis antes de escrever código), geração de boilerplate FastAPI/Pydantic/pytest e cobertura rápida de cenários de isolamento e borda.
2. **Onde a intervenção humana foi essencial (e o que precisou corrigir):**
   - **Qualidade de código / padrões atuais:** substituição de `Depends()` em valor default (`ruff B008`) por `Annotated[..., Depends(...)]`.
   - **Bugs sutis pegos por testes reais:** (a) acentuação pt-BR enviada em header HTTP (`X-Orbita-Budget-Warning`) quebrando encoding ASCII no `TestClient`; (b) comportamento de subcomando único do `Typer` exigindo `@app.callback()`; (c) filtro `filterwarnings` do pytest precisando de `:Warning` em vez de `:DeprecationWarning`; (d) dependência `python-multipart` necessária para `Form`/`UploadFile`.
   - **Decisões de produto e SDD pragmático:** pivotar o Órbita Office de CLI para interface web (`src/office/app.py`) pensando na persona não técnica, antecipar `01b-gateway-openapi` para melhorar a demo no Swagger e tratar ajustes de tooling via commits `chore:` sem poluir `openspec/specs/`.
