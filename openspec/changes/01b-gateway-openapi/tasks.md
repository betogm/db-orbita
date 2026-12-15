# Tasks — 01b-gateway-openapi

- [x] **T1. Esquema `APIKeyHeader` em `src/gateway/auth.py`**
  - Substituir `Header(alias="X-API-Key")` por `Security(APIKeyHeader(name="X-API-Key", auto_error=False))`.
  - *Teste:* `tests/gateway/test_tenant_isolation.py` continua passando sem regressão (`401`/`403`) + verificação do `securitySchemes` em `tests/gateway/test_openapi.py`.

- [x] **T2. Exemplos e `ErrorResponse` em `src/gateway/schemas.py`**
  - Adicionar `ErrorResponse` e `json_schema_extra["examples"]` em `CompletionRequest`.
  - *Teste:* `tests/gateway/test_openapi.py` valida presença de `examples` em `CompletionRequest`.

- [x] **T3. Tags, resumos e respostas documentadas em `src/gateway/main.py`**
  - Configurar `openapi_tags` (`Health`, `Tenants`, `Completions`) e `responses` (`401`/`403`) nos endpoints protegidos.
  - *Teste:* `tests/gateway/test_openapi.py` valida `/docs` (`200`), `/openapi.json` (`200`), tags e códigos documentados.
