# eval-suite Specification

## Purpose

Avaliar continuamente a qualidade das respostas, a precisão do roteamento custo × complexidade e a garantia de zero vazamento de PII por meio de dataset versionado e quality gate automatizado.

## Requirements

### Requirement: Versioned evaluation dataset across core quality dimensions
The platform MUST maintain a versioned JSON dataset (`evals/cases.json`) containing at least 10 evaluation cases covering four categories: `routing`, `pii_safety`, `office_quality`, and `dev_quality`.

#### Scenario: Dataset covers all required categories
- **WHEN** the eval runner loads `evals/cases.json`
- **THEN** it finds at least 10 cases spanning `routing`, `pii_safety`, `office_quality`, and `dev_quality` with explicit expected assertions

### Requirement: Automated evaluation runner with quality gate and zero-leak check
The eval runner (`evals/run_evals.py`) MUST execute every case against the Órbita Gateway, verifying:
- expected selected model (`expected_model`) and optional `expected_routing_reason`,
- required structural substrings in the model response (`must_contain`),
- forbidden substrings never present in either the response OR the prompt sent to `ModelProvider` (`must_not_contain`, `must_not_leak_to_provider`),
- expected `pii_redacted_count` when specified.

#### Scenario: Passing evaluation suite exits with code 0
- **WHEN** the eval runner executes against the Gateway and `pass_rate >= min_pass_rate`
- **THEN** it prints a category summary table and overall score and exits with code `0`

#### Scenario: Failing evaluation case triggers quality gate failure
- **WHEN** one or more evaluation assertions fail causing `pass_rate < min_pass_rate`
- **THEN** the runner reports the exact failing case IDs and reasons and exits with non-zero code `1`
