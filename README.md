# Plataforma Órbita — Gateway, Office e Dev

> **Desafio Técnico (Tech Lead)** — Vértice / Plataforma de IA corporativa multi-tenant.

## Visão Geral

A **Órbita** é composta por três frentes:
- **Órbita Gateway (`src/gateway/`)**: camada única de acesso a modelos de IA com isolamento multi-tenant, roteamento custo × complexidade, orçamento mensal por equipe (aviso/bloqueio), trilha de auditoria e mascaramento de PII (CPF e e-mail).
- **Órbita Office (`src/office/`)**: protótipo focado em áreas não técnicas (resumo e extração de ações de atas/e-mails corporativos com proteção de PII).
- **Órbita Dev (`src/dev/`)**: protótipo integrado ao fluxo de engenharia (revisão automatizada de `git diff` / PR via CLI).

## Mapa dos Entregáveis

| # | Entregável | Localização |
| :-: | :--- | :--- |
| 1 | Especificação antes do código (SDD / OpenSpec) | [openspec/](openspec/) |
| 2 | Código, testes automatizados e evals | [src/](src/), [tests/](tests/), [evals/](evals/) |
| 3 | Fluxos e protótipos (Office e Dev) | [docs/prototypes.md](docs/prototypes.md), [src/office/](src/office/), [src/dev/](src/dev/) |
| 4 | Documento de arquitetura e decisões | [docs/architecture.md](docs/architecture.md) |
| 5 | Roadmap de 12 meses | [docs/roadmap.md](docs/roadmap.md) |
| 6 | Registro de uso de IA e correções | [docs/ai-usage-log.md](docs/ai-usage-log.md) |
| 7 | Instruções para rodar | Este arquivo (`README.md`) |

## Como rodar (em construção)

> Pré-requisitos: Python 3.12+ e `uv` (ou `pip`).

```bash
# Instalar dependências
uv sync

# Rodar testes automatizados
uv run pytest

# Validar especificações OpenSpec
openspec validate
```
