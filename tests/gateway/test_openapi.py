from fastapi.testclient import TestClient

from src.gateway.config import GatewaySettings
from src.gateway.main import create_app


def _make_client() -> TestClient:
    app = create_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    return TestClient(app)


def test_swagger_ui_and_openapi_json_are_reachable() -> None:
    with _make_client() as client:
        docs_resp = client.get("/docs")
        assert docs_resp.status_code == 200
        assert "swagger-ui" in docs_resp.text.lower()

        schema_resp = client.get("/openapi.json")
        assert schema_resp.status_code == 200
        schema = schema_resp.json()
        assert schema["info"]["title"] == "Órbita Gateway"
        tag_names = {t["name"] for t in schema["tags"]}
        assert {"Health", "Tenants", "Completions"}.issubset(tag_names)


def test_openapi_exposes_api_key_header_security_scheme() -> None:
    with _make_client() as client:
        schema = client.get("/openapi.json").json()
        schemes = schema["components"]["securitySchemes"]
        assert "APIKeyHeader" in schemes
        assert schemes["APIKeyHeader"]["type"] == "apiKey"
        assert schemes["APIKeyHeader"]["in"] == "header"
        assert schemes["APIKeyHeader"]["name"] == "X-API-Key"

        assert schema["paths"]["/v1/teams"]["get"]["security"] == [{"APIKeyHeader": []}]
        assert schema["paths"]["/v1/completions"]["post"]["security"] == [{"APIKeyHeader": []}]


def test_openapi_documents_completion_examples_and_error_responses() -> None:
    with _make_client() as client:
        schema = client.get("/openapi.json").json()
        completion_schema = schema["components"]["schemas"]["CompletionRequest"]
        assert "examples" in completion_schema
        assert len(completion_schema["examples"]) >= 2

        responses = schema["paths"]["/v1/completions"]["post"]["responses"]
        assert "200" in responses
        assert "401" in responses
        assert "403" in responses
