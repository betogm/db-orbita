# budget-enforcement Specification

## Purpose

Controlar o orçamento mensal de uso de IA por equipe dentro de cada tenant, emitindo avisos preventivos no limiar configurado (padrão 80%) e bloqueando novas requisições com HTTP 429 ao atingir 100%.

## Requirements

### Requirement: Monthly team budget warning threshold
The Gateway MUST track cumulative monthly spend (`YYYY-MM`) per `(tenant_id, team_id)` and emit a budget warning whenever the team's cumulative spend after processing a request reaches or exceeds its configured `warning_threshold` (default `80%`) while remaining below `100%`.

#### Scenario: Request crosses warning threshold
- **WHEN** a team has spent `75%` of its monthly budget and a new completion brings cumulative spend to `85%`
- **THEN** the Gateway completes the request with HTTP `200`, sets `budget_warning` to a non-null warning message in the JSON response, and includes the `X-Orbita-Budget-Warning` response header

#### Scenario: Request stays below warning threshold
- **WHEN** a team's cumulative spend after the request remains strictly below `warning_threshold`
- **THEN** the Gateway completes the request with HTTP `200`, sets `budget_warning` to `null`, and omits the warning header

### Requirement: Monthly team budget hard block
The Gateway MUST block new inference requests with HTTP `429 Too Many Requests` when the team's cumulative monthly spend has already reached `100%` of `monthly_budget_usd` OR when the estimated cost of the incoming request would exceed `monthly_budget_usd`, without invoking any `ModelProvider`.

#### Scenario: Team has exhausted monthly budget
- **WHEN** a team's cumulative spend for the current month is `>= monthly_budget_usd` and a user submits `POST /v1/completions`
- **THEN** the Gateway responds with HTTP `429 Too Many Requests`, does NOT call the `ModelProvider`, and records a `blocked_budget` entry in the audit trail

#### Scenario: Tenant budget isolation
- **WHEN** team `engenharia` in tenant `acme` exhausts `100%` of its budget
- **THEN** team `engenharia` in tenant `vertice` remains unaffected and can still execute completions normally

### Requirement: Tenant-scoped budget status endpoint
The Gateway SHALL expose `GET /v1/teams/{team_id}/budget` returning the current month (`year_month`), `monthly_budget_usd`, `spent_usd`, `remaining_usd`, `utilization_pct`, and `status` (`ok`, `warning`, `blocked`), strictly isolated by authenticated tenant.

#### Scenario: Querying own team budget status
- **WHEN** tenant `vertice` calls `GET /v1/teams/engenharia/budget`
- **THEN** the Gateway returns HTTP `200` with accurate spend and remaining balance for `(vertice, engenharia)`

#### Scenario: Querying another tenant's team budget
- **WHEN** tenant `vertice` calls `GET /v1/teams/operacoes/budget`
- **THEN** the Gateway responds with HTTP `403 Forbidden`
