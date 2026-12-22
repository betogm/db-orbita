# openapi-docs Specification

## Purpose

Publicar documentação interativa OpenAPI/Swagger do Órbita Gateway com autenticação global via `APIKeyHeader` (`X-API-Key`), tags organizadas, exemplos prontos de payload e respostas de erro documentadas.

## Requirements

### Requirement: Interactive Swagger UI and OpenAPI schema publication
The Gateway MUST expose an interactive Swagger UI at `GET /docs` and a valid OpenAPI JSON specification at `GET /openapi.json` organized by functional tags (`Health`, `Tenants`, `Completions`).

#### Scenario: Swagger UI and OpenAPI schema are reachable
- **WHEN** a client requests `GET /docs` and `GET /openapi.json`
- **THEN** both endpoints respond with HTTP `200` and `/openapi.json` contains the configured API title, version, and tags (`Health`, `Tenants`, `Completions`)

### Requirement: APIKeyHeader security scheme for Swagger Authorize button
The Gateway MUST declare the `X-API-Key` authentication mechanism using OpenAPI `apiKey` in `header` (`APIKeyHeader`), enabling global authorization in Swagger UI while preserving HTTP `401 Unauthorized` behavior for missing or invalid keys.

#### Scenario: OpenAPI schema exposes X-API-Key security scheme
- **WHEN** a client inspects `components.securitySchemes` in `GET /openapi.json`
- **THEN** there is an `apiKey` scheme targeting header `X-API-Key` referenced by protected endpoints (`/v1/teams`, `/v1/completions`)

### Requirement: Documented payload examples and error responses
The Gateway SHALL include realistic request examples for `CompletionRequest` and document `401` and `403` error responses on protected endpoints in the OpenAPI schema.

#### Scenario: Completion endpoint documents examples and 401/403 responses
- **WHEN** a client inspects `/v1/completions` and `CompletionRequest` in `GET /openapi.json`
- **THEN** `CompletionRequest` exposes ready-to-use examples and `POST /v1/completions` documents responses `200`, `401`, and `403`
