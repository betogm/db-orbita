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


def _bind_dev_cli_to_gateway(monkeypatch, gateway_app) -> None:
    """Conecta os helpers HTTP da Dev CLI ao Gateway real em memória para testes."""
    gw_client = TestClient(gateway_app)

    def _fake_completion(**kwargs) -> httpx.Response:
        payload = {
            "team_id": kwargs["team_id"],
            "user_id": kwargs["user_id"],
            "prompt": kwargs["prompt"],
        }
        if kwargs.get("task_type") is not None:
            payload["task_type"] = kwargs["task_type"]
        resp = gw_client.post(
            "/v1/completions",
            headers={"X-API-Key": kwargs["api_key"]},
            json=payload,
        )
        return httpx.Response(status_code=resp.status_code, content=resp.content)

    def _fake_budget(**kwargs) -> httpx.Response:
        resp = gw_client.get(
            f"/v1/teams/{kwargs['team_id']}/budget",
            headers={"X-API-Key": kwargs["api_key"]},
        )
        return httpx.Response(status_code=resp.status_code, content=resp.content)

    def _fake_audit(**kwargs) -> httpx.Response:
        resp = gw_client.get(
            f"/v1/audit?team_id={kwargs['team_id']}&limit={kwargs.get('limit', 5)}",
            headers={"X-API-Key": kwargs["api_key"]},
        )
        return httpx.Response(status_code=resp.status_code, content=resp.content)

    monkeypatch.setattr(dev_cli, "send_completion", _fake_completion)
    monkeypatch.setattr(dev_cli, "fetch_budget", _fake_budget)
    monkeypatch.setattr(dev_cli, "fetch_audit", _fake_audit)


def test_dev_chat_interactive_session_shows_consumption_and_slash_commands(monkeypatch) -> None:
    gateway_app = create_gateway_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    _bind_dev_cli_to_gateway(monkeypatch, gateway_app)
    monkeypatch.setattr(
        dev_cli,
        "read_git_diff",
        lambda staged=False: "diff --git a/a.py b/a.py\n+x = 1\n",
    )

    user_inputs = (
        "/help\n"
        "Explique o padrão Repository em 1 frase.\n"
        "/diff\n"
        "/budget\n"
        "/audit\n"
        "/exit\n"
    )

    result = runner.invoke(
        dev_cli.app,
        ["chat", "--team", "engenharia", "--user", "dev@vertice.com.br"],
        input=user_inputs,
    )

    assert result.exit_code == 0
    assert "Comandos Disponíveis" in result.output
    assert "orbita-fast" in result.output
    assert "orbita-reasoning" in result.output
    assert "Tokens:" in result.output
    assert "Sessão:" in result.output
    assert "Consumo Mensal da Equipe" in result.output
    assert "Trilha de Auditoria" in result.output
    assert "Resumo de Consumo da Sessão" in result.output
    assert "Chamadas concluídas: 2" in result.output


def test_dev_chat_survives_budget_429_without_crashing(monkeypatch) -> None:
    gateway_app = create_gateway_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    gateway_app.state.db.set_team_budget("vertice", "engenharia", monthly_budget_usd=0.0)
    _bind_dev_cli_to_gateway(monkeypatch, gateway_app)

    result = runner.invoke(
        dev_cli.app,
        ["chat", "--team", "engenharia", "--user", "dev@vertice.com.br"],
        input="Oi\n/budget\n/exit\n",
    )

    assert result.exit_code == 0
    assert "HTTP 429" in result.output
    assert "BLOCKED" in result.output
    assert "Resumo de Consumo da Sessão" in result.output
    assert "Traceback" not in result.output
