from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import httpx
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

app = typer.Typer(
    name="orbita-dev",
    help="Órbita Dev CLI — revisão de git diff e sessão interativa via Órbita Gateway.",
    no_args_is_help=True,
)
console = Console()


@dataclass
class SessionUsage:
    requests: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def record(self, data: dict[str, Any]) -> None:
        usage = data.get("usage", {})
        self.requests += 1
        self.input_tokens += int(usage.get("input_tokens", 0))
        self.output_tokens += int(usage.get("output_tokens", 0))
        self.cost_usd += float(data.get("cost_usd", 0.0))


@app.callback()
def main() -> None:
    """CLI do Órbita Dev para revisão técnica e chat interativo integrados ao Gateway."""


def read_git_diff(staged: bool = False) -> str:
    cmd = ["git", "diff", "--staged"] if staged else ["git", "diff"]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "Falha ao executar git diff.")
    return proc.stdout


def send_completion(
    *,
    prompt: str,
    team_id: str,
    user_id: str,
    gateway_url: str,
    api_key: str,
    task_type: str | None = None,
    http_client: httpx.Client | None = None,
) -> httpx.Response:
    url = f"{gateway_url.rstrip('/')}/v1/completions"
    payload: dict[str, Any] = {
        "team_id": team_id,
        "user_id": user_id,
        "prompt": prompt,
    }
    if task_type is not None:
        payload["task_type"] = task_type
    headers = {"X-API-Key": api_key}

    if http_client is not None:
        return http_client.post(url, json=payload, headers=headers)
    with httpx.Client(timeout=20.0) as client:
        return client.post(url, json=payload, headers=headers)


def send_code_review(
    *,
    diff_text: str,
    team_id: str,
    user_id: str,
    gateway_url: str,
    api_key: str,
    http_client: httpx.Client | None = None,
) -> httpx.Response:
    return send_completion(
        prompt=diff_text,
        team_id=team_id,
        user_id=user_id,
        gateway_url=gateway_url,
        api_key=api_key,
        task_type="code_review",
        http_client=http_client,
    )


def fetch_budget(
    *,
    team_id: str,
    gateway_url: str,
    api_key: str,
    http_client: httpx.Client | None = None,
) -> httpx.Response:
    url = f"{gateway_url.rstrip('/')}/v1/teams/{team_id}/budget"
    headers = {"X-API-Key": api_key}
    if http_client is not None:
        return http_client.get(url, headers=headers)
    with httpx.Client(timeout=10.0) as client:
        return client.get(url, headers=headers)


def fetch_audit(
    *,
    team_id: str,
    gateway_url: str,
    api_key: str,
    limit: int = 5,
    http_client: httpx.Client | None = None,
) -> httpx.Response:
    url = f"{gateway_url.rstrip('/')}/v1/audit?team_id={team_id}&limit={limit}"
    headers = {"X-API-Key": api_key}
    if http_client is not None:
        return http_client.get(url, headers=headers)
    with httpx.Client(timeout=10.0) as client:
        return client.get(url, headers=headers)


def _format_error(resp: httpx.Response) -> str:
    try:
        detail = resp.json().get("detail", resp.text)
    except ValueError:
        detail = resp.text

    if resp.status_code == 429:
        return f"[bold red]Bloqueado por orçamento (HTTP 429):[/bold red] {detail}"
    if resp.status_code in (401, 403):
        return (
            f"[bold red]Falha de autenticação/autorização (HTTP {resp.status_code}):[/bold red] "
            f"{detail}"
        )
    return f"[bold red]Erro do Gateway (HTTP {resp.status_code}):[/bold red] {detail}"


def _render_completion_panel(
    data: dict[str, Any],
    *,
    title: str,
    session_usage: SessionUsage | None = None,
) -> None:
    if data.get("budget_warning"):
        console.print(f"[bold yellow]AVISO DE ORÇAMENTO:[/bold yellow] {data['budget_warning']}")

    usage = data.get("usage", {})
    in_tok = int(usage.get("input_tokens", 0))
    out_tok = int(usage.get("output_tokens", 0))
    tot_tok = int(usage.get("total_tokens", in_tok + out_tok))

    meta_line = (
        f"[dim]Modelo:[/dim] [cyan]{data['model']}[/cyan] ({data['routing_reason']})  |  "
        f"[dim]Tokens:[/dim] {tot_tok} (in:{in_tok}/out:{out_tok})  |  "
        f"[dim]Custo:[/dim] ${float(data['cost_usd']):.6f}"
    )
    if session_usage is not None:
        meta_line += f"  |  [dim]Sessão:[/dim] ${session_usage.cost_usd:.6f}"
    meta_line += f"  |  [dim]PII:[/dim] {data.get('pii_redacted_count', 0)}"

    body = f"{data['content']}\n\n{meta_line}"
    console.print(Panel(body, title=title, border_style="cyan"))


def _render_budget_panel(budget: dict[str, Any]) -> None:
    status_val = str(budget.get("status", "ok"))
    color = {"ok": "green", "warning": "yellow", "blocked": "red"}.get(status_val, "white")
    pct = float(budget.get("utilization_pct", 0.0))
    filled = min(20, max(0, round(pct / 5.0)))
    bar = "█" * filled + "░" * (20 - filled)

    body = (
        f"[bold]Equipe:[/bold] {budget['team_id']} (tenant: {budget['tenant_id']})  "
        f"[bold]Mês:[/bold] {budget['year_month']}\n"
        f"[bold]Consumo:[/bold] [{color}]{bar}[/{color}] {pct:.2f}% "
        f"([bold {color}]{status_val.upper()}[/bold {color}])\n"
        f"[bold]Gasto:[/bold] ${float(budget['spent_usd']):.6f}  |  "
        f"[bold]Restante:[/bold] ${float(budget['remaining_usd']):.6f}  |  "
        f"[bold]Teto mensal:[/bold] ${float(budget['monthly_budget_usd']):.2f}"
    )
    console.print(Panel(body, title="Consumo Mensal da Equipe", border_style=color))


def _render_audit_table(entries: list[dict[str, Any]]) -> None:
    if not entries:
        console.print("[dim]Nenhum registro na trilha de auditoria para esta equipe ainda.[/dim]")
        return

    table = Table(title="Trilha de Auditoria (últimas chamadas)")
    table.add_column("Timestamp", style="dim")
    table.add_column("Usuário")
    table.add_column("Modelo", style="cyan")
    table.add_column("Status")
    table.add_column("Custo USD", justify="right")
    table.add_column("PII", justify="right")

    for row in entries:
        st = str(row.get("status", ""))
        st_fmt = "[green]completed[/green]" if st == "completed" else f"[red]{st}[/red]"
        table.add_row(
            str(row.get("timestamp", ""))[:19].replace("T", " "),
            str(row.get("user_id", "")),
            str(row.get("model", "")),
            st_fmt,
            f"${float(row.get('cost_usd', 0.0)):.6f}",
            str(row.get("pii_redacted_count", 0)),
        )
    console.print(table)


def _render_help() -> None:
    help_text = (
        "[bold cyan]/diff[/bold cyan]    — Envia `git diff` local para revisão (`orbita-reasoning`)\n"
        "[bold cyan]/staged[/bold cyan]  — Envia `git diff --staged` para revisão\n"
        "[bold cyan]/budget[/bold cyan]  — Mostra o consumo e orçamento mensal da equipe\n"
        "[bold cyan]/audit[/bold cyan]   — Lista as últimas 5 requisições na trilha de auditoria\n"
        "[bold cyan]/help[/bold cyan]    — Exibe esta lista de comandos\n"
        "[bold cyan]/exit[/bold cyan]    — Encerra a sessão exibindo o resumo de consumo"
    )
    console.print(Panel(help_text, title="Comandos Disponíveis", border_style="cyan"))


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
        console.print(_format_error(resp))
        raise typer.Exit(code=1)

    _render_completion_panel(resp.json(), title="Órbita Dev — Revisão Técnica")


@app.command("chat")
def chat(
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
    """Inicia sessão interativa (estilo REPL) conectada ao Órbita Gateway com métricas de consumo."""
    session = SessionUsage()

    budget_line = "[dim]Orçamento mensal: indisponível (Gateway offline ou sem acesso)[/dim]"
    try:
        initial_budget = fetch_budget(team_id=team, gateway_url=url, api_key=api_key)
        if initial_budget.status_code == 200:
            b = initial_budget.json()
            budget_line = (
                f"Orçamento mensal ({b['year_month']}): "
                f"${float(b['spent_usd']):.6f} / ${float(b['monthly_budget_usd']):.2f} "
                f"({float(b['utilization_pct']):.2f}% — {str(b['status']).upper()})"
            )
    except httpx.HTTPError:
        pass

    banner = (
        f"[bold]Equipe:[/bold] {team}  |  [bold]Usuário:[/bold] {user}  |  "
        f"[bold]Gateway:[/bold] {url}\n"
        f"{budget_line}\n"
        "[dim]Digite sua pergunta ou use /diff, /staged, /budget, /audit, /help, /exit[/dim]"
    )
    console.print(Panel(banner, title="Órbita Dev — Modo Interativo", border_style="blue"))

    while True:
        try:
            raw = input("orbita-dev > ")
        except (EOFError, KeyboardInterrupt):
            console.print()
            break

        line = raw.strip()
        if not line:
            continue

        cmd = line.lower()
        if cmd in ("/exit", "/quit"):
            break
        if cmd == "/help":
            _render_help()
            continue

        if cmd == "/budget":
            try:
                b_resp = fetch_budget(team_id=team, gateway_url=url, api_key=api_key)
            except httpx.HTTPError:
                console.print(f"[bold red]Erro de conexão com o Gateway em {url}.[/bold red]")
                continue
            if b_resp.status_code == 200:
                _render_budget_panel(b_resp.json())
            else:
                console.print(_format_error(b_resp))
            continue

        if cmd == "/audit":
            try:
                a_resp = fetch_audit(team_id=team, gateway_url=url, api_key=api_key, limit=5)
            except httpx.HTTPError:
                console.print(f"[bold red]Erro de conexão com o Gateway em {url}.[/bold red]")
                continue
            if a_resp.status_code == 200:
                _render_audit_table(a_resp.json())
            else:
                console.print(_format_error(a_resp))
            continue

        if cmd in ("/diff", "/staged"):
            is_staged = cmd == "/staged"
            try:
                diff_text = read_git_diff(staged=is_staged)
            except RuntimeError as exc:
                console.print(f"[bold red]Erro ao ler git diff:[/bold red] {exc}")
                continue
            if not diff_text.strip():
                console.print("[yellow]Nenhuma alteração encontrada no diff para revisar.[/yellow]")
                continue
            prompt_to_send = diff_text
            task_type: str | None = "code_review"
            panel_title = "Órbita Dev — Revisão Técnica"
        else:
            prompt_to_send = line
            task_type = None
            panel_title = "Órbita Dev — Resposta"

        try:
            resp = send_completion(
                prompt=prompt_to_send,
                team_id=team,
                user_id=user,
                gateway_url=url,
                api_key=api_key,
                task_type=task_type,
            )
        except httpx.HTTPError:
            console.print(
                f"[bold red]Erro de conexão:[/bold red] Não foi possível alcançar o Órbita Gateway em {url}."
            )
            continue

        if resp.status_code != 200:
            console.print(_format_error(resp))
            continue

        data = resp.json()
        session.record(data)
        _render_completion_panel(data, title=panel_title, session_usage=session)

    # Resumo final de consumo da sessão + saldo mensal atualizado
    summary_lines = [
        f"[bold]Chamadas concluídas:[/bold] {session.requests}",
        (
            f"[bold]Tokens consumidos na sessão:[/bold] {session.total_tokens} "
            f"(in: {session.input_tokens} / out: {session.output_tokens})"
        ),
        f"[bold]Custo total da sessão:[/bold] ${session.cost_usd:.6f}",
    ]
    try:
        final_budget = fetch_budget(team_id=team, gateway_url=url, api_key=api_key)
        if final_budget.status_code == 200:
            fb = final_budget.json()
            summary_lines.append(
                f"[bold]Consumo mensal da equipe ({fb['team_id']}):[/bold] "
                f"${float(fb['spent_usd']):.6f} / ${float(fb['monthly_budget_usd']):.2f} "
                f"({float(fb['utilization_pct']):.2f}% — {str(fb['status']).upper()})"
            )
    except httpx.HTTPError:
        pass

    console.print(Panel("\n".join(summary_lines), title="Resumo de Consumo da Sessão", border_style="green"))


if __name__ == "__main__":
    os.environ.setdefault("ORBITA_GATEWAY_URL", "http://127.0.0.1:8000")
    app()
