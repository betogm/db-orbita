# tenant-isolation Specification

## Purpose

Autenticar cada requisição por chave de cliente (`X-API-Key`) e garantir isolamento lógico estrito de equipes, dados, consumo e auditoria entre tenants distintos na Plataforma Órbita.

## Requirements

### Requirement: Tenant and caller identification
The Gateway MUST authenticate every inference request using an API key mapped to a specific `tenant_id`, and MUST require caller identification (`team_id` and `user_id`) scoped to that tenant.

#### Scenario: Valid tenant API key and team membership
- **WHEN** a client sends `POST /v1/completions` with a valid `X-API-Key` belonging to tenant `vertice` and a `team_id` registered under `vertice`
- **THEN** the Gateway resolves the tenant context (`tenant_id = "vertice"`) and processes the request

#### Scenario: Missing or invalid API key
- **WHEN** a client sends `POST /v1/completions` without `X-API-Key` or with an unknown API key
- **THEN** the Gateway responds with HTTP `401 Unauthorized` and does not invoke any model provider

#### Scenario: Cross-tenant team access attempt
- **WHEN** a client authenticates with an API key for tenant `vertice` but specifies a `team_id` belonging to tenant `acme`
- **THEN** the Gateway responds with HTTP `403 Forbidden` and does not process the request

### Requirement: Strict data isolation between tenants
The Gateway SHALL isolate all persisted records (tenants, teams, requests) by `tenant_id` so that queries executed in the context of one tenant never return or mutate records belonging to another tenant.

#### Scenario: Listing tenant resources only returns own tenant data
- **WHEN** tenant `vertice` queries tenant-scoped endpoints (such as team status or request history)
- **THEN** the response contains ONLY records where `tenant_id = "vertice"` and zero records from `acme`

#### Scenario: Seeded multi-tenant environment
- **WHEN** the Gateway initializes its SQLite database in development/demo mode
- **THEN** at least two isolated tenants (`vertice` and `acme`) with distinct API keys and teams are provisioned
