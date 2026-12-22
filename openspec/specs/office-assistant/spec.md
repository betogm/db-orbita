# office-assistant Specification

## Purpose

Fornecer a interface web desacoplada do Órbita Office para resumo e extração de ações de atas e e-mails corporativos via Órbita Gateway, exibindo visibilidade de PII mascarada, modelo, custo e alertas de orçamento.

## Requirements

### Requirement: Summarize corporate text or file via Gateway HTTP API
The Órbita Office Web (`GET /` for the HTML form and `POST /summarize` for submission) MUST accept text input and/or uploaded text files along with `team_id` and `user_id`, send a `POST /v1/completions` request with `task_type = "meeting_summary"` to the configured Gateway URL using `X-API-Key`, and NEVER import internal Gateway modules directly.

#### Scenario: Web form is served at root
- **WHEN** a user opens `GET /` on the Office Web application
- **THEN** the application responds with HTTP `200` and renders an HTML form accepting text, optional file upload, `team_id`, and `user_id`

#### Scenario: Successful summary with PII masking visibility
- **WHEN** a user submits `POST /summarize` with a meeting note (pasted text and/or uploaded file) containing a CPF and an e-mail
- **THEN** the Office Web calls the Gateway HTTP API and renders the summary content, selected model, `cost_usd`, and the count of redacted PII items (`pii_redacted_count`)

#### Scenario: Budget warning or block is surfaced clearly to the user
- **WHEN** the Gateway returns a `budget_warning` (HTTP `200`) or blocks the request (HTTP `429`)
- **THEN** the Office Web clearly displays the warning banner on `200`, or displays a friendly budget-exhausted message on `429`

#### Scenario: Empty submission is validated without calling Gateway
- **WHEN** a user submits `POST /summarize` with neither text nor an uploaded file
- **THEN** the Office Web displays a friendly validation message and does NOT send an HTTP request to the Gateway
