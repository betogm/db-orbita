from fastapi.testclient import TestClient

from src.gateway.config import GatewaySettings
from src.gateway.db import AuditLogRecord
from src.gateway.governance import current_year_month, utc_now_iso
from src.gateway.main import create_app


def _make_app():
    return create_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))


def test_budget_ok_below_warning_threshold() -> None:
    app = _make_app()
    with TestClient(app) as client:
        resp = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-vertice-key"},
            json={
                "team_id": "juridico",
                "user_id": "carla@vertice.com.br",
                "prompt": "Resumo curto.",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["budget_warning"] is None
        assert "X-Orbita-Budget-Warning" not in resp.headers


def test_budget_emits_warning_when_crossing_threshold() -> None:
    app = _make_app()
    db = app.state.db
    # Define orçamento pequeno ($1.00) e simula gasto prévio de $0.82 (82% >= 80%)
    db.set_team_budget("vertice", "juridico", monthly_budget_usd=1.0, warning_threshold=0.8)
    db.insert_audit_log(
        AuditLogRecord(
            request_id="seed-spend-1",
            tenant_id="vertice",
            team_id="juridico",
            user_id="seed",
            timestamp=utc_now_iso(),
            year_month=current_year_month(),
            model="orbita-reasoning",
            routing_reason="complex_task_type",
            input_tokens=100,
            output_tokens=100,
            cost_usd=0.82,
            status="completed",
            pii_redacted_count=0,
        )
    )

    with TestClient(app) as client:
        resp = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-vertice-key"},
            json={
                "team_id": "juridico",
                "user_id": "carla@vertice.com.br",
                "prompt": "Resumo curto.",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["budget_warning"] is not None
        assert "juridico" in body["budget_warning"]
        assert "X-Orbita-Budget-Warning" in resp.headers

        budget_resp = client.get(
            "/v1/teams/juridico/budget",
            headers={"X-API-Key": "orbita-vertice-key"},
        )
        assert budget_resp.status_code == 200
        assert budget_resp.json()["status"] == "warning"


def test_budget_blocks_at_100_pct_without_calling_provider_and_logs_audit() -> None:
    app = _make_app()
    db = app.state.db
    db.set_team_budget("acme", "engenharia", monthly_budget_usd=0.5, warning_threshold=0.8)
    db.insert_audit_log(
        AuditLogRecord(
            request_id="seed-exhausted",
            tenant_id="acme",
            team_id="engenharia",
            user_id="seed",
            timestamp=utc_now_iso(),
            year_month=current_year_month(),
            model="orbita-reasoning",
            routing_reason="complex_task_type",
            input_tokens=100,
            output_tokens=100,
            cost_usd=0.5,
            status="completed",
            pii_redacted_count=0,
        )
    )

    provider_called = False
    real_registry = app.state.providers

    class FailIfCalledRegistry:
        def get(self, model_name: str):
            nonlocal provider_called
            provider_called = True
            return real_registry.get(model_name)

    app.state.providers = FailIfCalledRegistry()

    with TestClient(app) as client:
        resp = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-acme-key"},
            json={
                "team_id": "engenharia",
                "user_id": "dev@acme.com",
                "prompt": "Revise este código.",
                "task_type": "code_review",
            },
        )
        assert resp.status_code == 429
        assert provider_called is False

        audit_resp = client.get(
            "/v1/audit?team_id=engenharia",
            headers={"X-API-Key": "orbita-acme-key"},
        )
        assert audit_resp.status_code == 200
        entries = audit_resp.json()
        assert entries[0]["status"] == "blocked_budget"
        assert entries[0]["cost_usd"] == 0.0
        assert entries[0]["model"] == "orbita-reasoning"


def test_budget_exhaustion_in_one_tenant_does_not_affect_other_tenant() -> None:
    app = _make_app()
    db = app.state.db
    # Esgota 'engenharia' na Acme
    db.set_team_budget("acme", "engenharia", monthly_budget_usd=0.0, warning_threshold=0.8)

    with TestClient(app) as client:
        r_acme = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-acme-key"},
            json={"team_id": "engenharia", "user_id": "dev@acme.com", "prompt": "Oi"},
        )
        assert r_acme.status_code == 429

        # 'engenharia' na Vértice segue operando normalmente
        r_vertice = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-vertice-key"},
            json={"team_id": "engenharia", "user_id": "dev@vertice.com.br", "prompt": "Oi"},
        )
        assert r_vertice.status_code == 200


def test_budget_endpoint_forbids_cross_tenant_team() -> None:
    app = _make_app()
    with TestClient(app) as client:
        resp = client.get(
            "/v1/teams/operacoes/budget",
            headers={"X-API-Key": "orbita-vertice-key"},
        )
        assert resp.status_code == 403
