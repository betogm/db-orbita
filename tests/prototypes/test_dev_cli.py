from pathlib import Path

import httpx
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from src.dev import cli as dev_cli
from src.gateway.config import GatewaySettings
from src.gateway.main import create_app as create_gateway_app

runner = CliRunner()


def test_dev_cli_module_does_not_import_gateway() -> None:
    source = Path("src/dev/cli.py").read_text(encoding="utf-8")
    assert "src.gateway" not in source


def test_dev_cli_reviews_diff_file_and_routes_to_reasoning(
    tmp_path: Path, monkeypatch
) -> None:
    gateway_app = create_gateway_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    gw_client = TestClient(gateway_app)

    def _fake_send(**kwargs) -> httpx.Response:
        resp = gw_client.post(
            "/v1/completions",
            headers={"X-API-Key": kwargs["api_key"]},
            json={
                "team_id": kwargs["team_id"],
                "user_id": kwargs["user_id"],
                "prompt": kwargs["diff_text"],
                "task_type": "code_review",
            },
        )
        return httpx.Response(status_code=resp.status_code, content=resp.content)

    monkeypatch.setattr(dev_cli, "send_code_review", _fake_send)

    diff_file = tmp_path / "sample.diff"
    diff_file.write_text("diff --git a/app.py b/app.py\n+secret = 'hardcoded'\n", encoding="utf-8")

    result = runner.invoke(
        dev_cli.app,
        [
            "review",
            "--diff-file",
            str(diff_file),
            "--team",
            "engenharia",
            "--user",
            "dev@vertice.com.br",
        ],
    )
    assert result.exit_code == 0
    assert "orbita-reasoning" in result.output
    assert "Segurança" in result.output


def test_dev_cli_empty_diff_exits_zero_without_calling_gateway(
    tmp_path: Path, monkeypatch
) -> None:
    called = False

    def _fail_send(**_kwargs) -> httpx.Response:
        nonlocal called
        called = True
        raise AssertionError("Gateway não deve ser chamado para diff vazio")

    monkeypatch.setattr(dev_cli, "send_code_review", _fail_send)

    empty_diff = tmp_path / "empty.diff"
    empty_diff.write_text("   \n", encoding="utf-8")

    result = runner.invoke(dev_cli.app, ["review", "--diff-file", str(empty_diff)])
    assert result.exit_code == 0
    assert called is False
    assert "Nenhuma alteração encontrada" in result.output


def test_dev_cli_handles_budget_429_cleanly(tmp_path: Path, monkeypatch) -> None:
    def _budget_blocked(**_kwargs) -> httpx.Response:
        return httpx.Response(
            status_code=429,
            json={"detail": "Orçamento mensal da equipe 'engenharia' excedido."},
        )

    monkeypatch.setattr(dev_cli, "send_code_review", _budget_blocked)

    diff_file = tmp_path / "change.diff"
    diff_file.write_text("diff --git a/x.py b/x.py\n+print(1)\n", encoding="utf-8")

    result = runner.invoke(dev_cli.app, ["review", "--diff-file", str(diff_file)])
    assert result.exit_code == 1
    assert "HTTP 429" in result.output
    assert "Traceback" not in result.output
