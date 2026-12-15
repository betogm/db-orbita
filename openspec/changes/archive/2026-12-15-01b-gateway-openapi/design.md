# Design — 01b-gateway-openapi

## Mudanças Técnicas

1. **`src/gateway/auth.py`:**
   - Declarar `api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False, description="Chave de API do tenant (ex: orbita-vertice-key ou orbita-acme-key)")`.
   - Usar `x_api_key: Annotated[str | None, Security(api_key_header)]` em `get_tenant_context`.
   - Mantém `auto_error=False` para continuar retornando exatamente `401 Unauthorized` com as mensagens em pt-BR (sem regressão nos testes existentes).

2. **`src/gateway/schemas.py`:**
   - Adicionar `ErrorResponse(detail: str)` para documentar respostas `401` e `403` no OpenAPI.
   - Adicionar `model_config = ConfigDict(json_schema_extra={"examples": [...]})` em `CompletionRequest` com dois exemplos prontos (um simples para `orbita-fast` e um `code_review` para `orbita-reasoning`).

3. **`src/gateway/main.py`:**
   - Configurar `openapi_tags` na instância `FastAPI` (`Health`, `Tenants`, `Completions`).
   - Anotar cada rota com `tags`, `summary`, `description` e `responses={401: ..., 403: ...}`.

## Decisões & Trade-offs

- **`auto_error=False` no `APIKeyHeader`:** o padrão do FastAPI com `auto_error=True` retorna `403` quando o header está ausente; usar `auto_error=False` preserva `401 Unauthorized` semanticamente correto e já especificado em `tenant-isolation`.
