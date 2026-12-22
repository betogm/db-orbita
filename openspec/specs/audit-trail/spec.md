# audit-trail Specification

## Purpose

Garantir rastreabilidade imutável de todas as requisições governadas (concluídas ou bloqueadas por orçamento) no Órbita Gateway, com consulta estritamente isolada por tenant.

## Requirements

### Requirement: Immutable audit record for every governed request
The Gateway MUST persist an immutable audit log entry in SQLite for every authenticated and team-authorized `POST /v1/completions` request — whether `completed` or `blocked_budget` — capturing `request_id`, `tenant_id`, `team_id`, `user_id`, `timestamp` (UTC ISO-8601), `year_month`, `model`, `routing_reason`, `input_tokens`, `output_tokens`, `cost_usd`, `status`, and `pii_redacted_count`.

#### Scenario: Completed request creates audit entry
- **WHEN** a valid completion request succeeds
- **THEN** an audit entry is persisted with `status = "completed"`, the exact `model`, `cost_usd`, `user_id`, `timestamp`, and `pii_redacted_count` matching the response

#### Scenario: Budget-blocked request creates audit entry
- **WHEN** a request is rejected with HTTP `429` due to budget exhaustion
- **THEN** an audit entry is persisted with `status = "blocked_budget"`, `cost_usd = 0.0`, and the intended `model` selected by the router

### Requirement: Tenant-isolated audit query endpoint
The Gateway SHALL expose `GET /v1/audit` (supporting optional query filters `team_id` and `limit`) returning audit entries ordered from most recent to oldest, strictly scoped to the authenticated `tenant_id`.

#### Scenario: Audit listing never leaks cross-tenant records
- **WHEN** both `vertice` and `acme` execute completions and `vertice` calls `GET /v1/audit`
- **THEN** the response contains ONLY audit entries where `tenant_id = "vertice"` and zero entries from `acme`
