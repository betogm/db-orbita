from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Annotated

import httpx
import typer
from rich.console import Console
from rich.panel import Panel

app = typer.Typer(
    name="orbita-dev",
    help="Órbita Dev CLI — revisão automatizada de git diff/PR via Órbita Gateway.",
    no_args_is_help=True,
)
console = Console()


@app.callback()
def main() -> None:
    """CLI do Órbita Dev para revisão técnica integrada ao Git."""


def read_git_diff(staged: bool = False) -> str:
    cmd = ["git", "diff", "--staged"] if staged else ["git", "diff"]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "Falha ao executar git diff.")
    return proc.stdout


def send_code_review(
    *,
    diff_text: str,
    team_id: str,
    user_id: str,
    gateway_url: str,
    api_key: str,
    http_client: httpx.Client | None = None,
) -> httpx.Response:
    url = f"{gateway_url.rstrip('/')}/v1/completions"
    payload = {
        "team_id": team_id,
        "user_id": user_id,
        "prompt": diff_text,
        "task_type": "code_review",
    }
    headers = {"X-API-Key": api_key}

    if http_client is not None:
        return http_client.post(url, json=payload, headers=headers)
    with httpx.Client(timeout=20.0) as client:
        return client.post(url, json=payload, headers=headers)


@app.command("review")
def review(
    diff_file: Annotated[
        Path | None,
        typer.Option("--diff-file", help="Arquivo .diff para revisar em vez de executar git diff."),
    ] = None,
    staged: Annotated[
        bool,
        typer.Option("--staged", help="Revisar alterações staged (git diff --staged)."),
    ] = False,
    team: Annotated[
        str,
        typer.Option("--team", help="ID da equipe no tenant."),
    ] = "engenharia",
    user: Annotated[
        str,
        typer.Option("--user", help="Identificador do desenvolvedor."),
    ] = "dev@vertice.com.br",
    url: Annotated[
        str,
        typer.Option("--url", envvar="ORBITA_GATEWAY_URL", help="URL base do Órbita Gateway."),
    ] = "http://127.0.0.1:8000",
    api_key: Annotated[
        str,
        typer.Option("--api-key", envvar="ORBITA_API_KEY", help="X-API-Key do tenant."),
    ] = "orbita-vertice-key",
) -> None:
    """Envia um git diff para revisão técnica governada pelo Órbita Gateway."""
    if diff_file is not None:
        if not diff_file.exists():
            console.print(f"[bold red]Erro:[/bold red] Arquivo não encontrado: {diff_file}")
            raise typer.Exit(code=1)
        diff_text = diff_file.read_text(encoding="utf-8", errors="replace")
    else:
        try:
            diff_text = read_git_diff(staged=staged)
        except RuntimeError as exc:
            console.print(f"[bold red]Erro ao ler git diff:[/bold red] {exc}")
            raise typer.Exit(code=1) from None

    if not diff_text.strip():
        console.print("[yellow]Nenhuma alteração encontrada no diff para revisar.[/yellow]")
        raise typer.Exit(code=0)

    try:
        resp = send_code_review(
            diff_text=diff_text,
            team_id=team,
            user_id=user,
            gateway_url=url,
            api_key=api_key,
        )
    except httpx.HTTPError:
        console.print(
            f"[bold red]Erro de conexão:[/bold red] Não foi possível alcançar o Órbita Gateway em {url}."
        )
        raise typer.Exit(code=1) from None

    if resp.status_code != 200:
        try:
            detail = resp.json().get("detail", resp.text)
        except ValueError:
            detail = resp.text

        if resp.status_code == 429:
            console.print(
                f"[bold red]Bloqueado por orçamento (HTTP 429):[/bold red] {detail}"
            )
        elif resp.status_code in (401, 403):
            console.print(
                f"[bold red]Falha de autenticação/autorização (HTTP {resp.status_code}):[/bold red] {detail}"
            )
        else:
            console.print(
                f"[bold red]Erro do Gateway (HTTP {resp.status_code}):[/bold red] {detail}"
            )
        raise typer.Exit(code=1)

    data = resp.json()
    if data.get("budget_warning"):
        console.print(f"[bold yellow]AVISO DE ORÇAMENTO:[/bold yellow] {data['budget_warning']}")

    footer = (
        f"Modelo: {data['model']} ({data['routing_reason']}) | "
        f"Custo: ${data['cost_usd']:.6f} | "
        f"PII mascarada: {data.get('pii_redacted_count', 0)}"
    )
    console.print(Panel(data["content"], title="Órbita Dev — Revisão Técnica", subtitle=footer))


if __name__ == "__main__":
    # Mantém compatibilidade com variáveis de ambiente padrão
    os.environ.setdefault("ORBITA_GATEWAY_URL", "http://127.0.0.1:8000")
    app()
