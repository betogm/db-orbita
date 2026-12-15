# Tasks — 03-prototypes-office-dev

- [ ] **T1. Documentar fluxos ponta a ponta (`docs/prototypes.md`)**
  - Criar diagramas Mermaid ponta a ponta do fluxo do usuário para **Órbita Office** (Web) e **Órbita Dev** (CLI), cada um acompanhado da nota de 1 linha justificando a escolha do fluxo.

- [ ] **T2. Implementar protótipo Órbita Office Web (`src/office/app.py`)**
  - Adicionar dependência `python-multipart` (`uv add python-multipart`) para suportar `Form` e `UploadFile` no FastAPI.
  - Implementar factory `create_office_app(gateway_url=..., api_key=..., http_client=...)` com:
    - `GET /`: página HTML limpa com formulário (texto colado, upload opcional de arquivo `.txt`/`.md`, `team_id`, `user_id`).
    - `POST /summarize`: valida submissão vazia (sem chamar Gateway), envia `POST /v1/completions` (`task_type="meeting_summary"`) via `httpx` e renderiza resultado, modelo, custo, `pii_redacted_count`, aviso (`budget_warning`) ou erro amigável (`401`/`403`/`429`).
  - Garantir zero imports de `src.gateway.*`.
  - *Teste:* `tests/prototypes/test_office_web.py` cobrindo `GET /`, sucesso com PII (texto e arquivo), aviso de orçamento (`200`), bloqueio (`429`) e submissão vazia (sem chamada HTTP).

- [ ] **T3. Implementar protótipo Órbita Dev CLI (`src/dev/cli.py`)**
  - Implementar comando `review` (Typer + Rich) lendo `--diff-file` ou saída de `git diff` (com suporte opcional a `--staged`), enviando `POST /v1/completions` (`task_type="code_review"`) via `httpx` e exibindo checklist técnico, modelo (`orbita-reasoning`), `routing_reason`, custo e tratamento limpo de diff vazio e erros `401`/`403`/`429`.
  - Garantir zero imports de `src.gateway.*`.
  - *Teste:* `tests/prototypes/test_dev_cli.py` cobrindo diff válido, diff vazio (sem chamada HTTP) e erro `429`.

- [ ] **T4. Atualizar `README.md` e `docs/ai-usage-log.md`**
  - Adicionar instruções de execução do Órbita Office Web (`uvicorn src.office.app:app --port 8001`) e do Órbita Dev CLI (`uv run python -m src.dev.cli review`) no `README.md` e registrar a sessão em `docs/ai-usage-log.md`.
