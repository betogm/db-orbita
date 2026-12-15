from fastapi.testclient import TestClient

from src.gateway.config import GatewaySettings
from src.gateway.main import create_app


def _make_client() -> TestClient:
    app = create_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    return TestClient(app)


def test_health_endpoint() -> None:
    with _make_client() as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok", "service": "orbita-gateway"}


def test_completion_fast_route_returns_expected_metadata() -> None:
    with _make_client() as client:
        resp = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-vertice-key"},
            json={
                "team_id": "juridico",
                "user_id": "carla@vertice.com.br",
                "prompt": "Reescreva este aviso de forma cordial.",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["tenant_id"] == "vertice"
        assert body["team_id"] == "juridico"
        assert body["model"] == "orbita-fast"
        assert body["routing_reason"] == "default_fast_low_complexity"
        assert body["usage"]["total_tokens"] == (
            body["usage"]["input_tokens"] + body["usage"]["output_tokens"]
        )
        assert body["cost_usd"] > 0


def test_completion_reasoning_route_for_code_review() -> None:
    with _make_client() as client:
        resp = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-acme-key"},
            json={
                "team_id": "engenharia",
                "user_id": "dev@acme.com",
                "prompt": "diff --git a/auth.py b/auth.py\n+token = input()",
                "task_type": "code_review",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["tenant_id"] == "acme"
        assert body["model"] == "orbita-reasoning"
        assert body["routing_reason"] == "complex_task_type"
        assert "Segurança" in body["content"]
