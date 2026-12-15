# Capability: dev-code-review                                                                                                                                                                                                        

## ADDED Requirements                                                                                                                                                                                                                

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

