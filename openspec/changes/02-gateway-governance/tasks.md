# Tasks — 02-gateway-governance

- [ ] **T1. Mascaramento de PII (`src/gateway/pii.py`)**
  - Implementar validação de dígitos verificadores de CPF (`is_valid_cpf`) e função `mask_pii(text) -> PiiMaskResult` mascarando CPF (formatado e 11 dígitos válidos) e e-mail com `[CPF_REDACTED]` e `[EMAIL_REDACTED]`.
  - *Teste:* `tests/gateway/test_pii.py` cobrindo CPF formatado, CPF 11 dígitos válido, número de 11 dígitos não-CPF, e-mail e texto limpo.

- [ ] **T2. Persistência da trilha de auditoria e gasto mensal (`src/gateway/db.py`)**
  - Adicionar tabela `audit_logs` + índices, método `insert_audit_log(...)`, `get_monthly_spend(tenant_id, team_id, year_month)` e `list_audit_logs(tenant_id, team_id=None, limit=50)`.
  - *Teste:* `tests/gateway/test_audit.py` garantindo persistência e isolamento estrito entre `vertice` e `acme`.

- [ ] **T3. Motor de governança de orçamento (`src/gateway/governance.py`)**
  - Implementar cálculo de status do orçamento (`ok`, `warning`, `blocked`), pré-checagem de bloqueio (100%) e geração de mensagem de aviso (>= `warning_threshold`).
  - *Teste:* `tests/gateway/test_budget.py` cobrindo abaixo de 80%, cruzamento de 80% (aviso + header), bloqueio em 100% (HTTP 429) e isolamento de orçamento entre tenants com mesmo `team_id`.

- [ ] **T4. Integração no pipeline HTTP e novos endpoints (`src/gateway/schemas.py`, `src/gateway/main.py`)**
  - Atualizar `CompletionResponse` com `budget_warning`, `pii_redacted_count` e `pii_types_detected`.
  - Integrar pipeline `PII -> Routing -> Budget Pre-Check -> Provider -> Audit -> Budget Post-Check` em `POST /v1/completions` (com header `X-Orbita-Budget-Warning` quando aplicável).
  - Expor `GET /v1/teams/{team_id}/budget` e `GET /v1/audit`.
  - *Teste:* testes de integração ponta a ponta em `tests/gateway/test_budget.py`, `tests/gateway/test_audit.py` e `tests/gateway/test_pii.py` (incluindo spy/verificação de que o `ModelProvider` nunca recebe PII crua).
