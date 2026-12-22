# Tasks — 05-dev-interactive-cli

- [x] **T1. Refatorar helpers HTTP e adicionar subcomando `chat` em `src/dev/cli.py`**
  - Adicionar `send_completion`, `fetch_budget` e `fetch_audit` via `httpx` (zero imports de `src.gateway.*`).
  - Implementar `chat` com banner inicial (incluindo consumo mensal da equipe), loop REPL com slash commands (`/diff`, `/staged`, `/budget`, `/audit`, `/help`, `/exit`), exibição de tokens/custo por turno + acumulado da sessão, tratamento resiliente de `429` e resumo de consumo ao sair.
  - Exibir também tokens no rodapé do subcomando `review`.

- [x] **T2. Adicionar testes automatizados do modo interativo (`tests/prototypes/test_dev_cli.py`)**
  - Testar sessão interativa com prompt livre + exibição de tokens/custo + `/budget` + `/audit` + `/help` + `/exit`.
  - Testar `/diff` dentro do `chat` e resiliência a HTTP `429` sem derrubar o loop.

- [x] **T3. Atualizar documentação (`README.md`, `docs/prototypes.md`, `docs/presentation-script.md`, `docs/ai-usage-log.md`)**
  - Documentar o comando `uv run python -m src.dev.cli chat` e os slash commands.
