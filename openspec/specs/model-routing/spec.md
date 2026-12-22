# model-routing Specification

## Purpose

Rotear requisições de inferência de forma determinística entre modelos rápido/econômico (`orbita-fast`) e de raciocínio/custo maior (`orbita-reasoning`), com interface plugável de provedores e cálculo transparente de tokens e custo.

## Requirements

### Requirement: Cost vs. complexity routing policy
The Gateway MUST route each valid inference request to one of two models — `orbita-fast` (baixo custo, baixa latência) or `orbita-reasoning` (maior custo, maior capacidade de raciocínio) — based on a deterministic complexity evaluation rule.

#### Scenario: Simple and short prompt routes to orbita-fast
- **WHEN** a user sends a short, low-complexity prompt (e.g., length below threshold and without complex task signals)
- **THEN** the router selects `orbita-fast` and includes the routing reason in the response metadata

#### Scenario: Long prompt routes to orbita-reasoning
- **WHEN** a user sends a prompt whose estimated length exceeds the complexity character/token threshold (e.g., >= 400 characters)
- **THEN** the router selects `orbita-reasoning` and includes the routing reason in the response metadata

#### Scenario: High-complexity task hint or keywords route to orbita-reasoning
- **WHEN** a user sends a request with `task_type` in `["code_review", "architecture", "root_cause"]` or containing reasoning/code analysis signals (e.g., diffs, stack traces, multi-step analysis keywords)
- **THEN** the router selects `orbita-reasoning` regardless of short prompt length

### Requirement: Deterministic simulated model providers and cost calculation
The Gateway SHALL execute inference through a pluggable `ModelProvider` interface backed by deterministic simulated providers for `orbita-fast` and `orbita-reasoning`, returning response text, token counts (`input_tokens`, `output_tokens`), latency metadata, and calculated `cost_usd`.

#### Scenario: Cost reflects selected model pricing
- **WHEN** two requests with the same token count are executed on `orbita-fast` vs `orbita-reasoning`
- **THEN** the calculated `cost_usd` for `orbita-reasoning` is strictly higher than `orbita-fast` according to the configured price table

#### Scenario: Response includes routing and usage metadata
- **WHEN** `POST /v1/completions` succeeds
- **THEN** the JSON response returns `request_id`, `tenant_id`, `team_id`, `model`, `routing_reason`, `content`, `usage` (`input_tokens`, `output_tokens`), and `cost_usd`
