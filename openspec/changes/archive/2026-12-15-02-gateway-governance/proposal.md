# Proposal

## Why

Um gateway corporativo de IA não pode apenas encaminhar chamadas para modelos: ele precisa governar custos por equipe, garantir rastreabilidade completa para auditoria e impedir o vazamento de dados pessoais (LGPD) antes que saiam da organização. Esta change completa a Parte 1 do desafio adicionando governança ao núcleo do **Órbita Gateway**.

## What Changes

- **Orçamento mensal por equipe (`budget-enforcement`)**: controle de gasto acumulado por `(tenant_id, team_id, year_month)` com emissão de aviso ao atingir o limiar configurado (padrão 80%) e bloqueio rígido (`HTTP 429`) ao atingir/ultrapassar 100%, além de endpoint `GET /v1/teams/{team_id}/budget` isolado por tenant.
- **Trilha de auditoria (`audit-trail`)**: persistência imutável no SQLite de cada requisição (concluída ou bloqueada por orçamento) registrando quem pediu, quando, qual modelo, qual custo e quantidade de PII mascarada, com consulta isolada por tenant em `GET /v1/audit`.
- **Mascaramento de PII (`pii-masking`)**: detecção e mascaramento determinístico de **CPF** (formatado e não formatado com validação de dígitos verificadores) e **e-mail** antes de qualquer payload ser enviado ao `ModelProvider`.

### Non-Goals (Fora de escopo nesta change)

- Mascaramento via NER/LLM para nomes próprios ou endereços (apenas CPF e e-mail conforme requisito do desafio).
- Notificações externas assíncronas (Slack/e-mail/webhook) quando o orçamento atinge 80% — no MVA o aviso é retornado na resposta HTTP (`budget_warning` e cabeçalho `X-Orbita-Budget-Warning`) e registrado na auditoria.
- Retenção/expurgo automático ou exportação SIEM da trilha de auditoria (documentado para evolução 1 → 20 clientes).

## Capabilities

### New Capabilities
- `budget-enforcement`: Controle de orçamento mensal por equipe (aviso em limiar configurável e bloqueio em 100%) e consulta de consumo isolada por tenant.
- `audit-trail`: Registro imutável de auditoria para requisições concluídas e bloqueadas, com consulta filtrada estritamente por tenant.
- `pii-masking`: Detecção e mascaramento de CPF e e-mail no prompt antes do envio ao provedor de modelo, garantindo zero vazamento de PII ao provedor.

### Modified Capabilities
<!-- Nenhuma capability existente modificada -->

## Impact

- Novos módulos em `src/gateway/`: `pii.py` (mascaramento de CPF/e-mail) e `governance.py` (orçamento e auditoria).
- Evolução de `src/gateway/db.py` (tabela `audit_logs` e consultas agregadas mensais por `(tenant_id, team_id, year_month)`).
- Evolução de `src/gateway/schemas.py` e `src/gateway/main.py` (campos de governança em `CompletionResponse`, novos endpoints `GET /v1/audit` e `GET /v1/teams/{team_id}/budget`).
- Nova suíte de testes em `tests/gateway/` cobrindo PII, orçamento (normal, aviso, bloqueio) e isolamento da auditoria entre tenants.
