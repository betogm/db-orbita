# Tasks — 01-gateway-core

- [x] **T1. Configuração e contratos Pydantic (`src/gateway/config.py`, `src/gateway/schemas.py`)**
  - Definir `GatewaySettings`, tabela de preços dos modelos e modelos de request/response (`CompletionRequest`, `CompletionResponse`, `UsageInfo`).
  - *Teste:* validação de payload válido/inválido em `tests/gateway/test_schemas.py`.

- [x] **T2. Persistência SQLite e seed multi-tenant (`src/gateway/db.py`)**
  - Criar tabelas `tenants` e `teams` com chave composta `(tenant_id, id)` e função `seed_demo_data()` com tenants `vertice` e `acme`.
  - Garantir que todos os métodos de consulta exijam `tenant_id` explicitamente.
  - *Teste:* `tests/gateway/test_tenant_isolation.py` validando que consultas de `vertice` nunca retornam dados de `acme`.

- [x] **T3. Autenticação e resolução de contexto de tenant (`src/gateway/auth.py`)**
  - Implementar dependency FastAPI que lê `X-API-Key`, resolve `TenantContext` e valida que `team_id` pertence ao tenant autenticado (`401` para chave inválida, `403` para cross-tenant).
  - *Teste:* cenários de `401`, `403` e `200` em `tests/gateway/test_tenant_isolation.py`.

- [x] **T4. Roteador de custo vs. complexidade (`src/gateway/router.py`)**
  - Implementar `select_model(prompt, task_type)` com critérios de `task_type`, sinais de complexidade e tamanho do prompt.
  - *Teste:* `tests/gateway/test_routing.py` cobrindo cada regra e o fallback para `orbita-fast`.

- [x] **T5. Provedores simulados e cálculo de custo (`src/gateway/providers.py`)**
  - Implementar interface `ModelProvider` + `SimulatedFastProvider` e `SimulatedReasoningProvider` com respostas determinísticas contextualizadas para Office e Dev e cálculo preciso de tokens/custo.
  - *Teste:* `tests/gateway/test_providers.py` verificando diferença de custo e determinismo.

- [x] **T6. Endpoints FastAPI (`src/gateway/main.py`)**
  - Expor `GET /health` e `POST /v1/completions` integrando `auth`, `router` e `providers`.
  - *Teste:* testes de integração HTTP com `TestClient` em `tests/gateway/test_api_core.py`.
