# Design — 05-dev-interactive-cli

## Arquitetura do Subcomando `chat` (`src/dev/cli.py`)

Mantém desacoplamento total (`httpx` apenas) com três funções de transporte HTTP injetáveis/testáveis:
- `send_completion(prompt, team_id, user_id, gateway_url, api_key, task_type=None, http_client=None)` → `POST /v1/completions`
- `fetch_budget(team_id, gateway_url, api_key, http_client=None)` → `GET /v1/teams/{team_id}/budget`
- `fetch_audit(team_id, gateway_url, api_key, limit=5, http_client=None)` → `GET /v1/audit?team_id=...&limit=...`

> `send_code_review(...)` é mantido como wrapper fino sobre `send_completion(..., task_type="code_review")` para preservar compatibilidade total com os testes existentes.

## Fluxo Interativo e Exibição de Consumo

1. **Abertura da sessão:**
   - Exibe painel Rich com `team_id`, `user_id`, URL do Gateway, consumo mensal atual da equipe (caso `GET /v1/teams/{team_id}/budget` responda `200`) e lista resumida de slash commands (`/diff`, `/staged`, `/budget`, `/audit`, `/help`, `/exit`).
2. **Loop REPL (`orbita-dev > `):**
   - Lê linha via `input("orbita-dev > ")` (compatível com terminal real e `CliRunner(input=...)`), encerrando graciosamente em `EOFError` / `KeyboardInterrupt` / `/exit` / `/quit`.
   - Mantém estado de sessão em memória (`SessionUsage`: `requests`, `input_tokens`, `output_tokens`, `cost_usd`).
   - Em cada completion bem-sucedida (`200`), renderiza `Panel` Rich com:
     - Conteúdo da resposta
     - Rodapé com `Modelo`, `routing_reason`, `Tokens: total (in/out)`, `Custo: $...`, `Sessão: $...` e `PII mascarada`.
     - Banner amarelo quando `budget_warning` estiver presente.
   - Em erro `401`/`403`/`429` ou erro de rede, exibe mensagem acionável sem traceback e **mantém o loop ativo**.
3. **Encerramento (`/exit` ou `Ctrl+D`):**
   - Exibe resumo final da sessão (total de chamadas, tokens acumulados, custo da sessão e saldo mensal atualizado da equipe).
