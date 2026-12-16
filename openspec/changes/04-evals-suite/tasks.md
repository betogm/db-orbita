# Tasks — 04-evals-suite

- [ ] **T1. Criar dataset de avaliação (`evals/cases.json`)**
  - Definir 12 casos curados (3 `routing`, 3 `pii_safety`, 3 `office_quality`, 3 `dev_quality`) cobrindo roteamento, zero-leak de PII e qualidade estrutural das respostas.

- [ ] **T2. Implementar runner de evals (`evals/run_evals.py`)**
  - Implementar `run_eval_suite(cases_path)` com spy no `ModelProvider` para checar zero-leak, métricas por categoria/global, tabela Rich e opção `--min-pass-rate` / `--json-out` retornando exit code `0` ou `1`.

- [ ] **T3. Integrar suíte de evals no pytest (`tests/evals/test_eval_suite.py`)**
  - Validar que todos os 12 casos passam (`pass_rate == 1.0`), todas as 4 categorias estão cobertas e que um caso propositalmente quebrado falha corretamente o gate.

- [ ] **T4. Atualizar `README.md` e `docs/ai-usage-log.md`**
  - Documentar o comando `uv run python -m evals.run_evals` no `README.md` e registrar a sessão em `docs/ai-usage-log.md`.
