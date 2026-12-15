# Design — 01-gateway-core

## Visão Geral

O núcleo do **Órbita Gateway** será implementado como uma aplicação FastAPI em `src/gateway/` com persistência em SQLite (`sqlite3` padrão do Python com wrapper enxuto, evitando ORM pesado no MVA).

## Estrutura de Módulos

```text
src/gateway/
├── main.py          # App FastAPI, lifespan (init DB + seed), endpoints /health e /v1/completions
├── config.py        # Configurações (DB path, thresholds de roteamento, tabela de preços)
├── schemas.py       # Contratos Pydantic (CompletionRequest, CompletionResponse, Usage, etc.)
├── db.py            # Conexão SQLite, schema DDL, repositórios sempre filtrados por tenant_id
├── auth.py          # Dependency FastAPI que valida X-API-Key -> TenantContext e valida team_id
├── router.py        # Regra determinística de roteamento (fast/cheap vs reasoning/expensive)
└── providers.py     # Protocol ModelProvider + SimulatedFastProvider e SimulatedReasoningProvider
```

## Modelo de Dados (SQLite)

- `tenants(id TEXT PRIMARY KEY, name TEXT NOT NULL, api_key TEXT UNIQUE NOT NULL)`
- `teams(id TEXT NOT NULL, tenant_id TEXT NOT NULL, name TEXT NOT NULL, monthly_budget_usd REAL NOT NULL, warning_threshold REAL NOT NULL DEFAULT 0.8, PRIMARY KEY (tenant_id, id))`

> Nota: `monthly_budget_usd` e `warning_threshold` já ficam no schema de `teams` para evitar migração destrutiva na change `02-gateway-governance`.

## Regra de Roteamento (Fast/Cheap vs. Reasoning/Expensive)

A função `select_model(prompt: str, task_type: str | None) -> RoutingDecision` avalia em ordem:
1. **Sinal explícito de tarefa complexa:** se `task_type` ∈ `{"code_review", "architecture", "root_cause", "contract_analysis"}` → `orbita-reasoning` (`reason="complex_task_type"`).
2. **Sinal de código/análise profunda no texto:** presença de marcadores de diff (`diff --git`, `@@`), stack trace (`Traceback`) ou palavras-chave de raciocínio profundo (`analise criticamente`, `compare trade-offs`, `vulnerabilidade`, `arquitetura`) → `orbita-reasoning` (`reason="complexity_signals"`).
3. **Tamanho do prompt:** `len(prompt) >= 400` caracteres → `orbita-reasoning` (`reason="prompt_length_threshold"`).
4. **Caso contrário:** → `orbita-fast` (`reason="default_fast_low_complexity"`).

## Tabela de Preços Simulados (por 1.000 tokens)

| Modelo | Input / 1k tokens | Output / 1k tokens | Perfil |
| :--- | :---: | :---: | :--- |
| `orbita-fast` | $0.0005 | $0.0015 | Rápido, econômico, tarefas simples/curtas |
| `orbita-reasoning` | $0.0050 | $0.0150 | 10x mais caro, análise profunda/código/textos longos |

## Decisões & Trade-offs

- **Isolamento lógico via chave composta `(tenant_id, ...)` no SQLite** em vez de bancos separados por tenant: suficiente para o MVA e simples de testar em memória (`:memory:`), documentado na arquitetura para evoluir para RLS (PostgreSQL) ou database-per-tenant ao escalar para 20+ clientes.
- **Autenticação via `X-API-Key` estática** no MVA: permite foco total em isolamento e governança sem acoplar um IdP externo.
