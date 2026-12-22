# dev-code-review Specification

## Purpose

Fornecer a CLI desacoplada do Órbita Dev para revisão automatizada de git diff/PR via API HTTP do Órbita Gateway, com roteamento para modelo de raciocínio e tratamento limpo de erros de governança.

## Requirements

### Requirement: Review git diff or diff file via Gateway HTTP API                                                                                                                                                                   
The Órbita Dev CLI MUST obtain a code diff (from `--diff-file` or by executing `git diff` in the workspace), send a `POST /v1/completions` request with `task_type = "code_review"` to the configured Gateway URL using `X-API-Key`, 
and NEVER import internal Gateway modules directly.                                                                                                                                                                                  

#### Scenario: Successful code review routes to reasoning model                                                                                                                                                                      
- **WHEN** a developer runs the Dev CLI against a non-empty diff                                                                                                                                                                     
- **THEN** the CLI calls the Gateway HTTP API, exits with code `0`, and displays the review output, confirming `orbita-reasoning` selection, `routing_reason`, and `cost_usd`                                                        

#### Scenario: Empty diff exits gracefully without calling Gateway                                                                                                                                                                   
- **WHEN** a developer runs the Dev CLI and there are no diff changes to review
- **THEN** the CLI informs the user that there are no changes to review and exits with code `0` without making an HTTP request

#### Scenario: Gateway authentication or budget failure is handled cleanly
- **WHEN** the Gateway responds with HTTP `401`, `403`, or `429`
- **THEN** the CLI displays a clear actionable error message (without raw Python traceback) and exits with a non-zero status code

### Requirement: Interactive REPL chat session with slash commands and live consumption display
The Órbita Dev CLI MUST provide an interactive `chat` subcommand (`orbita-dev chat`) that runs a terminal REPL loop accepting both free-text prompts and slash commands (`/diff`, `/staged`, `/budget`, `/audit`, `/help`, `/exit`), communicating strictly over HTTP with the Órbita Gateway without importing `src.gateway.*`.

#### Scenario: Free-text prompt displays response, tokens, request cost and cumulative session cost
- **WHEN** a developer types a free-text prompt in `orbita-dev chat` and then exits with `/exit`
- **THEN** the CLI sends `POST /v1/completions`, displays the response panel with selected model, token breakdown (`input_tokens`, `output_tokens`, `total_tokens`), request `cost_usd`, cumulative session cost, and prints a session consumption summary on exit with exit code `0`

#### Scenario: Slash commands query live budget, audit trail and local git diff
- **WHEN** a developer runs `/budget`, `/audit`, or `/diff` inside `orbita-dev chat`
- **THEN** `/budget` fetches `GET /v1/teams/{team_id}/budget` and renders monthly spend, limit, remaining balance, utilization percentage and status; `/audit` fetches `GET /v1/audit` and renders recent entries; `/diff` sends the local diff with `task_type = "code_review"`

#### Scenario: Gateway budget block (HTTP 429) is displayed without crashing the interactive session
- **WHEN** the Gateway returns HTTP `429` during an interactive `chat` turn
- **THEN** the CLI displays a clear budget-exhausted message and keeps the REPL loop alive so the developer can inspect `/budget` or exit cleanly with `/exit`
