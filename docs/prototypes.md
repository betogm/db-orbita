# Protótipos — Órbita Office e Órbita Dev

Os dois protótipos foram construídos como **clientes desacoplados** que conversam com o **Órbita Gateway exclusivamente via HTTP (`POST /v1/completions`)**, sem importar nenhum módulo interno de `src/gateway/`.

---

## 1. Órbita Office — Resumo e Extração de Ações de Atas/E-mails (Web)

> **Por que escolhi este fluxo:** *É o gargalo mais frequente nas áreas não técnicas (jurídico, financeiro, operações) e evidencia imediatamente na interface o valor do mascaramento automático de CPF/e-mail e do roteamento econômico do Gateway.*

### Fluxo do usuário (ponta a ponta)

```mermaid
flowchart LR
    U["Usuário (Jurídico / Financeiro)"] -->|1. Acessa GET /| W["Órbita Office Web\n(FastAPI :8001)"]
    U -->|2. Cola ata/e-mail ou anexa .txt/.md\n+ informa team_id e user_id| W
    W -->|3. Valida entrada não vazia| W
    W -->|4. POST /v1/completions\nX-API-Key + task_type=meeting_summary| G["Órbita Gateway\n(FastAPI :8000)"]
    G -->|5. Mascara CPF e e-mail\nRoteia modelo + checa orçamento| M["ModelProvider\n(orbita-fast / orbita-reasoning)"]
    M -->|6. Resumo + tokens + custo| G
    G -->|7. Grava auditoria\nRetorna resposta + PII + aviso/429| W
    W -->|8. Exibe resumo, modelo,\ncusto, PII mascarada e alerta| U
```

### Como rodar
```bash
# Terminal 1 — Órbita Gateway
uv run uvicorn src.gateway.main:app --reload --port 8000

# Terminal 2 — Órbita Office Web
uv run uvicorn src.office.app:app --reload --port 8001
```
Acesse `http://127.0.0.1:8001` no navegador.

---

## 2. Órbita Dev — Revisão Automatizada de `git diff` / PR (CLI)

> **Por que escolhi este fluxo:** *Entrega valor imediato no fluxo diário de código (antes de abrir PR ou no pre-push) e demonstra o roteamento automático para o modelo de raciocínio (`orbita-reasoning`) sob controle de orçamento por equipe.*

### Fluxo do usuário (ponta a ponta)

```mermaid
flowchart LR
    D["Pessoa Desenvolvedora"] -->|1. Executa CLI:\norbita-dev review| C["Órbita Dev CLI\n(Typer + Rich)"]
    C -->|2. Lê git diff / --staged\nou --diff-file| C
    C -->|3a. Se diff vazio:\navisa e encerra exit 0| D
    C -->|3b. POST /v1/completions\nX-API-Key + task_type=code_review| G["Órbita Gateway\n(FastAPI :8000)"]
    G -->|4. Mascara PII + Roteia para\norbita-reasoning + checa orçamento| M["ModelProvider\n(orbita-reasoning)"]
    M -->|5. Checklist de segurança,\narquitetura e testes| G
    G -->|6. Grava auditoria\nRetorna revisão + custo + aviso/429| C
    C -->|7. Renderiza painel Rich\n(exit 0 ou exit != 0 em erro)| D
```

### Como rodar
```bash
# Com o Gateway rodando na porta 8000:
# Modo interativo (REPL com /diff, /staged, /budget, /audit, /help, /exit e consumo em tempo real)
uv run python -m src.dev.cli chat --team engenharia --user dev@vertice.com.br

# Modo one-shot: revisar alterações locais (git diff)
uv run python -m src.dev.cli review --team engenharia --user dev@vertice.com.br

# Revisar alterações staged (git diff --staged)
uv run python -m src.dev.cli review --staged --team engenharia --user dev@vertice.com.br

# Ou revisar um arquivo .diff específico
uv run python -m src.dev.cli review --diff-file caminho/do/arquivo.diff --team engenharia --user dev@vertice.com.br
```
