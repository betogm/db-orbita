# Proposal

## Why

Para validar que o **Órbita Gateway** sustenta casos de uso reais das duas frentes de produto da Vértice, precisamos prototipar um fluxo de alto valor para o **Órbita Office** (áreas não técnicas) e outro para o **Órbita Dev** (engenharia), ambos operando como clientes desacoplados que consomem exclusivamente a API HTTP do Gateway.

## What Changes

- **Documentação de fluxos (`docs/prototypes.md`)**: diagrama/storyboard ponta a ponta para Órbita Office e Órbita Dev, cada um acompanhado de uma nota de 1 linha justificando a escolha do fluxo.
- **Protótipo Órbita Office (`src/office/app.py`)**: interface web simples (FastAPI + HTML) para resumir atas/e-mails corporativos (via texto colado e/ou arquivo anexado), exibindo resposta do modelo, quantidade de PII mascarada (CPF/e-mail), modelo escolhido, custo e eventuais avisos/bloqueios de orçamento.
- **Protótipo Órbita Dev (`src/dev/cli.py`)**: CLI simples (Typer + Rich) integrado ao fluxo de código que lê um `git diff` (ou arquivo `.diff`), envia para revisão (`task_type="code_review"`) via Gateway e apresenta o checklist técnico, modelo selecionado (`orbita-reasoning`), custo e status do orçamento.
- **Cliente HTTP compartilhado ou dedicado** usando `httpx` (sem importar internals de `src/gateway/`), garantindo fronteira real de rede.

### Non-Goals (Fora de escopo nesta change)

- SPA frontend complexa (React/Vue) ou fluxo de login/SSO na UI web do Office (o MVA utiliza HTML simples servido pelo FastAPI).
- Agentes autônomos multi-turn que aplicam patches automaticamente no repositório Git.
- Suíte de evals de qualidade das respostas (será a change `04-evals-suite`).

## Capabilities

### New Capabilities
- `office-assistant`: Fluxo Web do Órbita Office para resumo e extração de ações de documentos/atas corporativas via Gateway com visibilidade de PII mascarada e custo.
- `dev-code-review`: Fluxo CLI do Órbita Dev para revisão automatizada de `git diff`/PR via Gateway com roteamento para modelo de raciocínio e visibilidade de governança.

### Modified Capabilities
<!-- Nenhuma capability existente modificada -->

## Impact

- Novo documento `docs/prototypes.md`.                                                                                                                                                                                               
- Novos módulos `src/office/app.py` e `src/dev/cli.py` (consumindo `POST /v1/completions` via `httpx`).                                                                                                                              
- Novos testes em `tests/prototypes/` usando `httpx.ASGITransport` ou mock HTTP para validar os fluxos ponta a ponta sem depender de servidor externo.                                                                               
