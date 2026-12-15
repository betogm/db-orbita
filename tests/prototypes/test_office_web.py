from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from src.gateway.config import GatewaySettings
from src.gateway.db import AuditLogRecord
from src.gateway.governance import current_year_month, utc_now_iso
from src.gateway.main import create_app as create_gateway_app
from src.office.app import create_office_app


def _make_integrated_office_client():
    """Conecta o Office Web ao Gateway real via HTTP in-process (ASGITransport)."""
    gateway_app = create_gateway_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    gateway_test_client = TestClient(gateway_app)

    def _dispatch(request: httpx.Request) -> httpx.Response:
        resp = gateway_test_client.request(
            method=request.method,
            url=str(request.url.path),
            headers=dict(request.headers),
            content=request.content,
        )
        return httpx.Response(
            status_code=resp.status_code,
            headers=resp.headers,
            content=resp.content,
        )

    mock_http = httpx.Client(transport=httpx.MockTransport(_dispatch))
    office_app = create_office_app(
        gateway_url="http://gateway.local",
        api_key="orbita-vertice-key",
        http_client=mock_http,
    )
    return gateway_app, TestClient(office_app)


def test_office_module_does_not_import_gateway() -> None:
    source = Path("src/office/app.py").read_text(encoding="utf-8")
    assert "src.gateway" not in source


def test_office_get_root_renders_form() -> None:
    _, client = _make_integrated_office_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert 'action="/summarize"' in resp.text
    assert 'name="team_id"' in resp.text
    assert 'name="file"' in resp.text


def test_office_summarize_text_with_pii_displays_redaction_and_cost() -> None:
    _, client = _make_integrated_office_client()
    resp = client.post(
        "/summarize",
        data={
            "team_id": "juridico",
            "user_id": "carla@vertice.com.br",
            "text": "Ata: cliente CPF 529.982.247-25, enviar contrato para joao@empresa.com.br.",
        },
    )
    assert resp.status_code == 200
    assert "Resumo Gerado" in resp.text
    assert "orbita-fast" in resp.text
    assert "PII mascarada:</strong> 2" in resp.text
    assert "529.982.247-25" not in resp.text.split("Resumo Gerado")[1]
    assert "joao@empresa.com.br" not in resp.text.split("Resumo Gerado")[1]


def test_office_summarize_uploaded_file() -> None:
    _, client = _make_integrated_office_client()
    resp = client.post(
        "/summarize",
        data={"team_id": "financeiro", "user_id": "lucas@vertice.com.br", "text": ""},
        files={"file": ("ata.txt", b"Fechamento trimestral aprovado sem pendencias.", "text/plain")},
    )
    assert resp.status_code == 200
    assert "Resumo Gerado" in resp.text
    assert "Fechamento trimestral aprovado" in resp.text


def test_office_empty_submission_does_not_call_gateway() -> None:
    called = False

    def _fail(_request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(500)

    office_app = create_office_app(
        gateway_url="http://gateway.local",
        api_key="orbita-vertice-key",
        http_client=httpx.Client(transport=httpx.MockTransport(_fail)),
    )
    client = TestClient(office_app)
    resp = client.post(
        "/summarize",
        data={"team_id": "juridico", "user_id": "carla@vertice.com.br", "text": "   "},
    )
    assert resp.status_code == 400
    assert called is False
    assert "Informe um texto ou anexe um arquivo" in resp.text


def test_office_surfaces_budget_warning_and_block() -> None:
    gateway_app, client = _make_integrated_office_client()
    db = gateway_app.state.db
    db.set_team_budget("vertice", "juridico", monthly_budget_usd=1.0, warning_threshold=0.8)
    db.insert_audit_log(
        AuditLogRecord(
            request_id="office-warn-seed",
            tenant_id="vertice",
            team_id="juridico",
            user_id="seed",
            timestamp=utc_now_iso(),
            year_month=current_year_month(),
            model="orbita-reasoning",
            routing_reason="complex_task_type",
            input_tokens=100,
            output_tokens=100,
            cost_usd=0.85,
            status="completed",
            pii_redacted_count=0,
        )
    )

    warn_resp = client.post(
        "/summarize",
        data={"team_id": "juridico", "user_id": "carla@vertice.com.br", "text": "Ata breve."},
    )
    assert warn_resp.status_code == 200
    assert "banner warning" in warn_resp.text

    # Agora esgota 100% do orçamento
    db.set_team_budget("vertice", "juridico", monthly_budget_usd=0.5, warning_threshold=0.8)
    block_resp = client.post(
        "/summarize",
        data={"team_id": "juridico", "user_id": "carla@vertice.com.br", "text": "Ata bloqueada."},
    )
    assert block_resp.status_code == 429
    assert "Orçamento mensal da equipe excedido" in block_resp.text
