from fastapi.testclient import TestClient

from src.gateway.config import GatewaySettings
from src.gateway.main import create_app


def _make_client() -> TestClient:
    app = create_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    return TestClient(app)


def test_completed_request_is_persisted_in_audit_trail() -> None:
    with _make_client() as client:
        comp = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-vertice-key"},
            json={
                "team_id": "financeiro",
                "user_id": "lucas@vertice.com.br",
                "prompt": "Resuma o fechamento do mês.",
            },
        )
        assert comp.status_code == 200
        comp_body = comp.json()

        audit = client.get("/v1/audit", headers={"X-API-Key": "orbita-vertice-key"})
        assert audit.status_code == 200
        entries = audit.json()
        assert len(entries) == 1
        assert entries[0]["request_id"] == comp_body["request_id"]
        assert entries[0]["user_id"] == "lucas@vertice.com.br"
        assert entries[0]["model"] == comp_body["model"]
        assert entries[0]["cost_usd"] == comp_body["cost_usd"]
        assert entries[0]["status"] == "completed"


def test_audit_endpoint_never_leaks_records_between_tenants() -> None:
    with _make_client() as client:
        client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-vertice-key"},
            json={
                "team_id": "engenharia",
                "user_id": "ana@vertice.com.br",
                "prompt": "Prompt da Vértice",
            },
        )
        client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-acme-key"},
            json={
                "team_id": "operacoes",
                "user_id": "bob@acme.com",
                "prompt": "Prompt da Acme",
            },
        )

        r_vertice = client.get("/v1/audit", headers={"X-API-Key": "orbita-vertice-key"})
        r_acme = client.get("/v1/audit", headers={"X-API-Key": "orbita-acme-key"})

        vertice_logs = r_vertice.json()
        acme_logs = r_acme.json()

        assert len(vertice_logs) == 1
        assert vertice_logs[0]["tenant_id"] == "vertice"
        assert vertice_logs[0]["user_id"] == "ana@vertice.com.br"

        assert len(acme_logs) == 1
        assert acme_logs[0]["tenant_id"] == "acme"
        assert acme_logs[0]["user_id"] == "bob@acme.com"


def test_audit_endpoint_forbids_filtering_by_foreign_team() -> None:
    with _make_client() as client:
        resp = client.get(
            "/v1/audit?team_id=operacoes",
            headers={"X-API-Key": "orbita-vertice-key"},
        )
        assert resp.status_code == 403
