# Design — 03-prototypes-office-dev

## Fronteira de Desacoplamento

- `src/office/` e `src/dev/` comunicam-se com o Gateway **exclusivamente via `httpx`** (`ORBITA_GATEWAY_URL`, padrão `http://127.0.0.1:8000`, e `ORBITA_API_KEY`, padrão `orbita-vertice-key`).
- Nenhum módulo em `src/office/` ou `src/dev/` pode importar `src.gateway.*`.

## Fluxos Escolhidos (e justificativa de 1 linha para `docs/prototypes.md`)

- **Órbita Office — Resumo e extração de ações de atas/e-mails com dados sensíveis:** *Escolhido por ser o gargalo mais frequente de áreas não técnicas e por evidenciar na prática o mascaramento de CPF/e-mail e o roteamento econômico do Gateway.*
- **Órbita Dev — Revisão automatizada de `git diff` antes de abrir PR:** *Escolhido por entregar valor imediato no fluxo diário de código e demonstrar o roteamento automático para o modelo de raciocínio (`orbita-reasoning`) sob controle de orçamento por equipe.*

## Estrutura de Módulos

```text
docs/prototypes.md     # Diagramas Mermaid ponta a ponta + nota de 1 linha de cada frente
src/office/app.py      # FastAPI Web UI (porta 8001): GET / (formulário HTML) + POST /summarize (texto e/ou upload) -> httpx -> Gateway
src/dev/cli.py         # Typer CLI: `review [--diff-file] [--staged] --team --user --url --api-key`
```

## Dica de Testabilidade

- **Órbita Office (`src/office/app.py`):** expor factory `create_office_app(gateway_url=..., api_key=..., http_client=...)` para testar `GET /` e `POST /summarize` com `TestClient` + `httpx.MockTransport` (ou `httpx.ASGITransport` apontando para o Gateway apenas dentro de `tests/`).
- **Órbita Dev (`src/dev/cli.py`):** injetar opcionalmente `httpx.Client` na função de envio para testar via `typer.testing.CliRunner` + `httpx.MockTransport` sem depender de porta real.
