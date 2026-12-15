# Design — 02-gateway-governance

## Pipeline de Governança em `POST /v1/completions`

Cada requisição autenticada executa exatamente nesta ordem:

```text
1. Auth & Team Check  ──► 401 (API key inválida) / 403 (cross-tenant team)
2. PII Masking        ──► mascara CPF e e-mail ANTES de rotear ou chamar o modelo
3. Model Routing      ──► seleciona orbita-fast ou orbita-reasoning (sobre o prompt mascarado)
4. Budget Pre-Check   ──► calcula gasto mensal atual + custo mínimo estimado:
                          se gasto_atual >= orçamento OU (gasto_atual + estimativa) > orçamento:
                              grava audit_log (status="blocked_budget", cost_usd=0.0)
                              retorna HTTP 429 Too Many Requests
5. Model Invocation   ──► chama ModelProvider com prompt JÁ mascarado
6. Audit Persistence  ──► grava audit_log (status="completed", cost_usd=result.cost_usd)
7. Budget Post-Check  ──► se novo_gasto >= warning_threshold * orçamento:
                              preenche budget_warning + header X-Orbita-Budget-Warning
8. HTTP 200 Response  ──► retorna CompletionResponse com metadados de governança
```

> **Invariante crítica:** O texto bruto contendo PII **nunca** é persistido no `audit_logs` nem enviado ao `ModelProvider`. Apenas contagem (`pii_redacted_count`) e tipos detectados são registrados.

## Modelo de Dados (Extensão em `src/gateway/db.py`)

Nova tabela `audit_logs`:
```sql
CREATE TABLE IF NOT EXISTS audit_logs (
    request_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    team_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    year_month TEXT NOT NULL,
    model TEXT NOT NULL,
    routing_reason TEXT NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL,
    cost_usd REAL NOT NULL,
    status TEXT NOT NULL,
    pii_redacted_count INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (tenant_id, team_id) REFERENCES teams(tenant_id, id)
);

CREATE INDEX IF NOT EXISTS idx_audit_tenant_team_month
    ON audit_logs (tenant_id, team_id, year_month);

CREATE INDEX IF NOT EXISTS idx_audit_tenant_timestamp
    ON audit_logs (tenant_id, timestamp DESC);
```

O consumo mensal da equipe é obtido por agregação direta sobre `audit_logs`:
```sql
SELECT COALESCE(SUM(cost_usd), 0.0)
FROM audit_logs
WHERE tenant_id = ? AND team_id = ? AND year_month = ? AND status = 'completed'
```
Essa abordagem evita divergência (*drift*) entre uma tabela separada de saldos e a trilha de auditoria — a trilha é a **fonte única de verdade** do gasto no MVA.

## Algoritmo de Mascaramento de PII (`src/gateway/pii.py`)

1. **E-mail:** regex padrão RFC-prático (`\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b`) → `[EMAIL_REDACTED]`.
2. **CPF formatado (`XXX.XXX.XXX-XX`):** detectado via `\b\d{3}\.\d{3}\.\d{3}-\d{2}\b` e mascarado como `[CPF_REDACTED]` (mesmo se usado com CPF fictício formatado em exemplos corporativos, evitando vazamento acidental).
3. **CPF não formatado (11 dígitos `\b\d{11}\b`):** validado pelo algoritmo oficial de dígitos verificadores (módulo 11, rejeitando sequências repetidas como `00000000000` ou `11111111111`) → só mascara se for um CPF matematicamente válido, preservando protocolos/IDs numéricos de 11 dígitos que não são CPF.

## Novos Endpoints e Contratos

- `GET /v1/teams/{team_id}/budget`: retorna `BudgetStatusResponse` (`tenant_id`, `team_id`, `year_month`, `monthly_budget_usd`, `warning_threshold`, `spent_usd`, `remaining_usd`, `utilization_pct`, `status`: `"ok" | "warning" | "blocked"`).
- `GET /v1/audit?team_id=<opt>&limit=<default 50, max 200>`: retorna `list[AuditLogEntry]` filtrado estritamente por `tenant.tenant_id`.
- `CompletionResponse` recebe campos aditivos:
  - `budget_warning: str | None = None`
  - `pii_redacted_count: int = 0`
  - `pii_types_detected: list[str] = []`

## Decisões & Trade-offs

- **Consumo mensal derivado de `audit_logs` via `SUM(cost_usd)`** em vez de contador mutável em `teams`: elimina risco de inconsistência entre auditoria e saldo no MVA; para 20+ clientes em alta concorrência, evolui para ledger transacional + cache Redis com reserva de cota (documentado em `docs/architecture.md`).
- **Pré-checagem com estimativa conservadora de custo:** calcula custo mínimo de input antes de chamar o modelo para bloquear imediatamente quando a equipe já atingiu 100% ou não tem saldo para o prompt.
