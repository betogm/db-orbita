from fastapi.testclient import TestClient

from src.gateway.config import GatewaySettings
from src.gateway.db import GatewayDB
from src.gateway.main import create_app


def _make_client() -> TestClient:
    app = create_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    return TestClient(app)


def test_db_lists_only_own_tenant_teams() -> None:
    db = GatewayDB(":memory:")
    db.init_schema()
    db.seed_demo_data()

    vertice_teams = db.list_teams("vertice")
    acme_teams = db.list_teams("acme")

    assert {t.id for t in vertice_teams} == {"engenharia", "juridico", "financeiro"}
    assert all(t.tenant_id == "vertice" for t in vertice_teams)
    assert {t.id for t in acme_teams} == {"engenharia", "operacoes"}
    assert all(t.tenant_id == "acme" for t in acme_teams)
    db.close()


def test_missing_or_invalid_api_key_returns_401() -> None:
    with _make_client() as client:
        payload = {
            "team_id": "engenharia",
            "user_id": "ana",
            "prompt": "Oi",
        }
        r_missing = client.post("/v1/completions", json=payload)
        assert r_missing.status_code == 401

        r_invalid = client.post(
            "/v1/completions",
            headers={"X-API-Key": "invalid-key"},
            json=payload,
        )
        assert r_invalid.status_code == 401


def test_cross_tenant_team_access_returns_403() -> None:
    with _make_client() as client:
        # 'operacoes' pertence apenas ao tenant 'acme', nunca ao tenant 'vertice'
        resp = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-vertice-key"},
            json={
                "team_id": "operacoes",
                "user_id": "ana",
                "prompt": "Resumo rápido",
            },
        )
        assert resp.status_code == 403


def test_teams_endpoint_is_strictly_isolated_per_tenant() -> None:
    with _make_client() as client:
        r_vertice = client.get("/v1/teams", headers={"X-API-Key": "orbita-vertice-key"})
        r_acme = client.get("/v1/teams", headers={"X-API-Key": "orbita-acme-key"})

        assert r_vertice.status_code == 200
        assert r_acme.status_code == 200

        vertice_data = r_vertice.json()
        acme_data = r_acme.json()

        assert all(t["tenant_id"] == "vertice" for t in vertice_data)
        assert "operacoes" not in {t["id"] for t in vertice_data}

        assert all(t["tenant_id"] == "acme" for t in acme_data)
        assert "juridico" not in {t["id"] for t in acme_data}
