# Proposal

## Why

Testes unitários validam contratos de código, mas plataformas de IA exigem **evals** (avaliações sistemáticas de comportamento e qualidade) para garantir que decisões de roteamento, proteção contra vazamento de PII e qualidade estrutural das respostas de **Órbita Office** e **Órbita Dev** não degradem ao evoluir prompts, regras ou provedores de modelo. Esta change entrega o requisito de evals do Entregável 2.

## What Changes

- Criação de um dataset curado em `evals/cases.json` com **12 casos** cobrindo 4 dimensões: roteamento custo × complexidade, privacidade/zero-leak de PII, qualidade estrutural de respostas do **Órbita Office** e qualidade estrutural de respostas do **Órbita Dev**.
- Criação do executor determinístico `evals/run_evals.py` que executa todos os casos sobre o **Órbita Gateway** (incluindo verificação de zero vazamento de PII no payload entregue ao `ModelProvider`), calcula taxa de aprovação por categoria e global, exibe relatório Rich no terminal e retorna *exit code* CI-friendly (`0` se `pass_rate >= min_pass_rate`, `1` caso contrário).
- Integração com `pytest` via `tests/evals/test_eval_suite.py` para garantir que a suíte de evals funcione como *quality gate* contínuo.

### Non-Goals (Fora de escopo nesta change)

- Uso de LLM-as-a-Judge externo pago (o MVA usa avaliadores determinísticos offline para reprodutibilidade e custo zero; a evolução para LLM-as-a-Judge em produção entra em `docs/architecture.md` e `docs/roadmap.md`).
- Dashboard web de histórico de evals ou integração com plataformas externas (Langfuse/Braintrust).

## Capabilities

### New Capabilities
- `eval-suite`: Conjunto versionado de casos de avaliação (`evals/cases.json`) e runner automatizado (`evals/run_evals.py`) que mede qualidade das respostas, aderência de roteamento e zero vazamento de PII com relatório e gate de aprovação.

### Modified Capabilities
<!-- Nenhuma capability existente modificada -->

## Impact

- Novos arquivos `evals/cases.json` e `evals/run_evals.py`.
- Novo arquivo de testes `tests/evals/test_eval_suite.py`.
- Atualização do `README.md` com o comando para executar os evals (`uv run python -m evals.run_evals`).
