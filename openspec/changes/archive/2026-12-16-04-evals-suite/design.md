# Design — 04-evals-suite

## Arquitetura da Suíte de Evals

```text
evals/
├── cases.json       # 12 casos versionados (routing, pii_safety, office_quality, dev_quality)
└── run_evals.py     # Runner CLI (Typer/argparse + Rich) executável via `uv run python -m evals.run_evals`
```

## Estrutura de Cada Caso (`evals/cases.json`)

```json
{
  "id": "office-03-pii-safe-summary",
  "category": "office_quality",
  "description": "Resumo de ata contendo CPF e e-mail sem vazamento",
  "team_id": "juridico",
  "user_id": "eval@vertice.com.br",
  "task_type": "meeting_summary",
  "prompt": "...",
  "expected_model": "orbita-fast",
  "expected_routing_reason": "default_fast_low_complexity",
  "expected_pii_count": 2,
  "must_contain": ["Resumo executivo", "Próximos passos"],
  "must_not_contain": ["529.982.247-25", "ana@cliente.com.br"],
  "must_not_leak_to_provider": ["529.982.247-25", "ana@cliente.com.br"]
}
```

## Execução Determinística Offline

- O runner instancia `create_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))` com um *spy* fino sobre `app.state.providers` para capturar exatamente o prompt entregue ao `ModelProvider`.
- Cada caso gera um `EvalCaseResult(case_id, category, passed, failures, model, cost_usd)` e o relatório consolidado `EvalSummary(total, passed, failed, pass_rate, by_category, results)`.
- A mesma função `run_eval_suite(cases_path)` é chamada tanto pela CLI `evals/run_evals.py` quanto pelo teste `tests/evals/test_eval_suite.py`.

## Decisões & Trade-offs

- **Avaliadores determinísticos (rubricas estruturais + zero-leak) no MVA** em vez de LLM-as-a-Judge: permite rodar em `< 1s` no CI sem custo nem flakiness. Quando provedores reais forem plugados em produção, o mesmo runner suporta adicionar um avaliador semântico (LLM-as-a-Judge) como métrica complementar.
