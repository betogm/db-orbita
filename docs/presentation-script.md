# Roteiro de Apresentação — 20 Minutos (Call)

> **Objetivo:** demonstrar visão de produto + liderança técnica + execução disciplinada com SDD, mantendo a call fluida e com tempo para perguntas.

---

## Cronograma Sugerido (18 min de apresentação + 2 min de folga)

| Tempo | Bloco | O que mostrar | Mensagem-chave |
| :---: | :--- | :--- | :--- |
| **0:00 – 2:30** | **1. Contexto & Disciplina SDD** | `git log --oneline` + `openspec list --specs` | Toda feature nasceu como spec validada (`proposal → specs → design → tasks`) **antes** do código; histórico auditável no Git. |
| **2:30 – 8:30** | **2. Demo ao Vivo (Gateway + Office + Dev + Evals)** | Swagger `:8000/docs`, Office Web `:8001`, Dev CLI e `evals/run_evals.py` | Mostrar na prática: isolamento `vertice` vs `acme` (`403`), roteamento `fast` vs `reasoning`, mascaramento de CPF/e-mail, orçamento (`80%` aviso / `429` bloqueio), auditoria e 12/12 evals. |
| **8:30 – 13:30** | **3. Arquitetura & MVA → 20 Clientes** | [docs/architecture.md](architecture.md) | Camada compartilhada vs. específica; trade-offs conscientes; **sinais objetivos** que disparam migração (SQLite→Postgres RLS, API Key→SSO/OIDC, Redis budget, DLP em camadas). |
| **13:30 – 16:30** | **4. Roadmap de 12 Meses** | [docs/roadmap.md](roadmap.md) | 4 fases trimestrais para time pequeno, o que fica explicitamente fora em cada fase e os **6 gatilhos que mudam a ordem**. |
| **16:30 – 18:00** | **5. Uso de IA & Aprendizados** | [docs/ai-usage-log.md](ai-usage-log.md) | Uso transparente de IA sob SDD + exemplos concretos de bugs reais corrigidos (header não-ASCII, Typer callback, `ruff B008`, pivot Office CLI→Web). |
| **18:00 – 20:00** | **6. Fechamento & Q&A** | — | Abrir para perguntas técnicas e de estratégia de produto. |

---

## Checklist Pré-Call (rodar 5 minutos antes)

```bash
# Terminal 1 — Subir o Órbita Gateway (porta 8000)
uv run uvicorn src.gateway.main:app --port 8000

# Terminal 2 — Subir o Órbita Office Web (porta 8001)
uv run uvicorn src.office.app:app --port 8001
```

Abrir no navegador:
- Aba 1: `http://127.0.0.1:8000/docs` (Swagger UI — clicar em **Authorize** com `orbita-vertice-key`)
- Aba 2: `http://127.0.0.1:8001` (Órbita Office Web)

### Comandos rápidos no Terminal 3 durante a demo

```bash
# 1. Mostrar disciplina SDD no Git e OpenSpec
git log --oneline -n 12
openspec list --specs

# 2. Demonstrar Órbita Dev CLI no modo interativo (perguntas, /diff, /budget, /audit, /exit)
uv run python -m src.dev.cli chat --team engenharia --user dev@vertice.com.br

# (Ou one-shot para CI/git hooks)
uv run python -m src.dev.cli review --team engenharia --user dev@vertice.com.br

# 3. Demonstrar testes automatizados (45/45) e suíte de Evals (12/12)
uv run pytest -q
uv run python -m evals.run_evals
```

### Exemplo pronto para colar no Órbita Office Web (`http://127.0.0.1:8001`)
> `Ata do jurídico: validar procuração do cliente CPF 529.982.247-25 e enviar minuta revisada para maria.silva@cliente.com.br até sexta-feira.`

*O que destacar ao clicar em Resumir:* `orbita-fast` selecionado, `PII mascarada: 2 (cpf, email)`, e nenhum dado pessoal apareceu no payload enviado ao modelo nem na resposta.
