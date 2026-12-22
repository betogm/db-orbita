# Proposal

## Why

O subcomando `review` do Órbita Dev é ideal para automação e git hooks (*one-shot*), mas desenvolvedores também valorizam uma sessão interativa no terminal (estilo `agy`) com slash commands (`/diff`, `/staged`, `/budget`, `/audit`, `/help`, `/exit`) e visibilidade contínua de consumo (tokens, custo da chamada, custo acumulado da sessão e consumo mensal da equipe). Adicionar um modo `chat` interativo torna o protótipo Órbita Dev mais próximo da experiência real de engenharia e fortalece a demonstração ao vivo.

## What Changes

- Adição do subcomando interativo `chat` em `src/dev/cli.py` (`uv run python -m src.dev.cli chat`), preservando 100% da compatibilidade com o subcomando `review`.
- Suporte a prompts livres e slash commands (`/diff`, `/staged`, `/budget`, `/audit`, `/help`, `/exit` / `/quit`) comunicando-se exclusivamente via API HTTP do Órbita Gateway (`POST /v1/completions`, `GET /v1/teams/{team_id}/budget`, `GET /v1/audit`), sem importar `src.gateway.*`.
- Exibição clara de consumo em cada interação (modelo, tokens de entrada/saída/total, custo da requisição, custo acumulado na sessão e consumo mensal da equipe via `/budget` e no encerramento da sessão).
- Novos testes automatizados em `tests/prototypes/test_dev_cli.py` cobrindo o loop interativo, slash commands, exibição de consumo e tratamento de HTTP `429` sem derrubar a sessão.

### Non-Goals (Fora de escopo nesta change)

- Dependências externas de TUI pesada (Textual/prompt_toolkit) — mantém a stack enxuta atual (`typer` + `rich` + `httpx`).
- Persistência de histórico de conversa multi-turn no servidor (cada turno é uma requisição independente ao Gateway).

## Capabilities

### New Capabilities
<!-- Nenhuma nova capability; extensão aditiva em dev-code-review -->

### Modified Capabilities
- `dev-code-review`: Adição de sessão interativa (`chat`) com slash commands (`/diff`, `/staged`, `/budget`, `/audit`, `/help`, `/exit`) e visibilidade detalhada de consumo (tokens, custo por requisição, acumulado da sessão e orçamento mensal da equipe).

## Impact

- Evolução de `src/dev/cli.py` (sem novas dependências no `pyproject.toml`).
- Novos testes em `tests/prototypes/test_dev_cli.py`.
- Atualização de `README.md`, `docs/prototypes.md`, `docs/presentation-script.md` e `docs/ai-usage-log.md`.
