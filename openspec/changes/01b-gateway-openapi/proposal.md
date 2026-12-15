# Proposal

## Why

O FastAPI expõe um Swagger básico por padrão, mas sem esquema de segurança `APIKeyHeader` (botão "Authorize"), sem exemplos prontos de payload e sem documentação estruturada de tags e erros (`401`/`403`). Configurar o contrato OpenAPI/Swagger agora garante uma experiência de avaliação e demonstração fluida antes de adicionar os endpoints de governança (`02-gateway-governance`).

## What Changes

- Migração da autenticação `X-API-Key` em `src/gateway/auth.py` de `Header(...)` para `fastapi.security.APIKeyHeader` (`auto_error=False`), habilitando o botão **Authorize** global no Swagger UI (`/docs`) sem alterar as mensagens e códigos HTTP `401`.
- Organização do contrato OpenAPI em `src/gateway/main.py` com tags (`Health`, `Tenants`, `Completions`), resumos, descrições e respostas de erro documentadas (`401`, `403`).
- Adição de exemplos prontos de payload em `CompletionRequest` (`src/gateway/schemas.py`) para facilitar testes interativos no Swagger UI.
- Adição de testes automatizados em `tests/gateway/test_openapi.py` garantindo a publicação do Swagger UI (`/docs`) e do schema OpenAPI (`/openapi.json`) com `securitySchemes`.

### Non-Goals (Fora de escopo nesta change)

- Geração de SDK client automático a partir do OpenAPI.
- Customização visual (CSS/tema) do Swagger UI ou autenticação OAuth2/JWT (fora do MVA).

## Capabilities

### New Capabilities
- `openapi-docs`: Documentação interativa OpenAPI/Swagger do Órbita Gateway com esquema de segurança `X-API-Key` (`APIKeyHeader`), tags, exemplos de payload e respostas de erro documentadas.

### Modified Capabilities
<!-- Nenhuma capability existente modificada -->

## Impact

- Ajustes em `src/gateway/auth.py`, `src/gateway/schemas.py` e `src/gateway/main.py`.
- Novo arquivo de testes `tests/gateway/test_openapi.py`.
- Todos os endpoints futuros (incluindo `02-gateway-governance`) herdam automaticamente o botão **Authorize** no Swagger UI.
