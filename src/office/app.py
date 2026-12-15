from __future__ import annotations

import html
import os
from typing import Annotated, Any

import httpx
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse


def _render_page(
    *,
    team_id: str = "juridico",
    user_id: str = "carla@vertice.com.br",
    text: str = "",
    result: dict[str, Any] | None = None,
    error_message: str | None = None,
) -> str:
    safe_team = html.escape(team_id)
    safe_user = html.escape(user_id)
    safe_text = html.escape(text)

    alert_html = ""
    if error_message:
        alert_html = (
            f'<div class="banner error" role="alert">{html.escape(error_message)}</div>'
        )

    result_html = ""
    if result is not None:
        warning_html = ""
        if result.get("budget_warning"):
            warning_html = (
                '<div class="banner warning" role="status">'
                f'{html.escape(str(result["budget_warning"]))}'
                "</div>"
            )

        pii_count = int(result.get("pii_redacted_count", 0))
        pii_types = ", ".join(result.get("pii_types_detected", [])) or "nenhum"
        content_safe = html.escape(str(result.get("content", "")))
        model_safe = html.escape(str(result.get("model", "")))
        reason_safe = html.escape(str(result.get("routing_reason", "")))
        cost_usd = float(result.get("cost_usd", 0.0))

        result_html = f"""
        {warning_html}
        <section class="card result">
            <h2>Resumo Gerado</h2>
            <pre class="output">{content_safe}</pre>
            <div class="meta">
                <span><strong>Modelo:</strong> {model_safe}</span>
                <span><strong>Motivo:</strong> {reason_safe}</span>
                <span><strong>Custo:</strong> ${cost_usd:.6f}</span>
                <span><strong>PII mascarada:</strong> {pii_count} ({html.escape(pii_types)})</span>
            </div>
        </section>
        """

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Órbita Office — Resumo Corporativo</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 820px; margin: 2rem auto; padding: 0 1rem; color: #1f2937; background: #f9fafb; }}
    header {{ margin-bottom: 1.5rem; }}
    h1 {{ margin: 0 0 0.25rem 0; font-size: 1.6rem; }}
    .subtitle {{ color: #4b5563; margin: 0; }}
    .card {{ background: #ffffff; border: 1px solid #e5e7eb; border-radius: 10px; padding: 1.25rem; margin-bottom: 1.25rem; }}
    .row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1rem; }}
    label {{ display: block; font-weight: 600; margin-bottom: 0.35rem; font-size: 0.9rem; }}
    input[type="text"], textarea, input[type="file"] {{ width: 100%; box-sizing: border-box; padding: 0.6rem; border: 1px solid #d1d5db; border-radius: 6px; font: inherit; }}
    textarea {{ min-height: 150px; resize: vertical; }}
    button {{ background: #2563eb; color: #fff; border: none; border-radius: 6px; padding: 0.7rem 1.25rem; font-weight: 600; cursor: pointer; margin-top: 0.75rem; }}
    button:hover {{ background: #1d4ed8; }}
    .banner {{ padding: 0.9rem 1rem; border-radius: 8px; margin-bottom: 1rem; font-weight: 500; }}
    .banner.warning {{ background: #fef3c7; border: 1px solid #f59e0b; color: #92400e; }}
    .banner.error {{ background: #fee2e2; border: 1px solid #ef4444; color: #991b1b; }}
    .output {{ white-space: pre-wrap; background: #f3f4f6; padding: 1rem; border-radius: 6px; font-family: ui-monospace, monospace; font-size: 0.92rem; }}
    .meta {{ display: flex; flex-wrap: wrap; gap: 1rem; font-size: 0.88rem; color: #374151; margin-top: 0.75rem; }}
  </style>
</head>
<body>
  <header>
    <h1>Órbita Office</h1>
    <p class="subtitle">Resumo e extração de ações de atas/e-mails com proteção automática de CPF e e-mail via Órbita Gateway.</p>
  </header>

  {alert_html}

  <section class="card">
    <form method="post" action="/summarize" enctype="multipart/form-data">
      <div class="row">
        <div>
          <label for="team_id">Equipe (team_id)</label>
          <input id="team_id" name="team_id" type="text" value="{safe_team}" required />
        </div>
        <div>
          <label for="user_id">Usuário (user_id)</label>
          <input id="user_id" name="user_id" type="text" value="{safe_user}" required />
        </div>
      </div>

      <div style="margin-bottom: 1rem;">
        <label for="text">Ata, e-mail ou documento (texto)</label>
        <textarea id="text" name="text" placeholder="Cole aqui a ata da reunião ou e-mail corporativo...">{safe_text}</textarea>
      </div>

      <div>
        <label for="file">Ou anexe um arquivo de texto (.txt / .md)</label>
        <input id="file" name="file" type="file" accept=".txt,.md,text/plain,text/markdown" />
      </div>

      <button type="submit">Resumir com Órbita Gateway</button>
    </form>
  </section>

  {result_html}
</body>
</html>"""


def create_office_app(
    gateway_url: str | None = None,
    api_key: str | None = None,
    http_client: httpx.Client | None = None,
) -> FastAPI:
    """Cria a aplicação web do Órbita Office (desacoplada do Gateway via HTTP)."""
    resolved_url = (gateway_url or os.getenv("ORBITA_GATEWAY_URL", "http://127.0.0.1:8000")).rstrip(
        "/"
    )
    resolved_key = api_key or os.getenv("ORBITA_API_KEY", "orbita-vertice-key")

    app = FastAPI(
        title="Órbita Office (Protótipo Web)",
        version="0.1.0",
        description="Interface web simples para áreas não técnicas consumindo o Órbita Gateway.",
    )

    def _call_gateway(payload: dict[str, Any]) -> httpx.Response:
        headers = {"X-API-Key": resolved_key}
        if http_client is not None:
            return http_client.post(f"{resolved_url}/v1/completions", json=payload, headers=headers)
        with httpx.Client(timeout=15.0) as client:
            return client.post(f"{resolved_url}/v1/completions", json=payload, headers=headers)

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(content=_render_page())

    @app.post("/summarize", response_class=HTMLResponse)
    async def summarize(
        team_id: Annotated[str, Form()] = "juridico",
        user_id: Annotated[str, Form()] = "carla@vertice.com.br",
        text: Annotated[str, Form()] = "",
        file: Annotated[UploadFile | None, File()] = None,
    ) -> HTMLResponse:
        parts: list[str] = []
        if text.strip():
            parts.append(text.strip())

        if file is not None and file.filename:
            raw_bytes = await file.read()
            decoded = raw_bytes.decode("utf-8", errors="replace").strip()
            if decoded:
                parts.append(decoded)

        combined_prompt = "\n\n".join(parts).strip()
        if not combined_prompt:
            return HTMLResponse(
                content=_render_page(
                    team_id=team_id,
                    user_id=user_id,
                    text=text,
                    error_message="Informe um texto ou anexe um arquivo não vazio para gerar o resumo.",
                ),
                status_code=400,
            )

        payload = {
            "team_id": team_id,
            "user_id": user_id,
            "prompt": combined_prompt,
            "task_type": "meeting_summary",
        }

        try:
            resp = _call_gateway(payload)
        except httpx.HTTPError:
            return HTMLResponse(
                content=_render_page(
                    team_id=team_id,
                    user_id=user_id,
                    text=text,
                    error_message=(
                        f"Não foi possível conectar ao Órbita Gateway em {resolved_url}. "
                        "Verifique se o serviço está em execução."
                    ),
                ),
                status_code=503,
            )

        if resp.status_code == 200:
            return HTMLResponse(
                content=_render_page(
                    team_id=team_id,
                    user_id=user_id,
                    text=text,
                    result=resp.json(),
                ),
                status_code=200,
            )

        detail = ""
        try:
            detail = str(resp.json().get("detail", ""))
        except ValueError:
            detail = resp.text

        if resp.status_code == 429:
            friendly = f"Orçamento mensal da equipe excedido — requisição bloqueada pelo Gateway. {detail}".strip()
        elif resp.status_code in (401, 403):
            friendly = f"Acesso negado pelo Gateway (HTTP {resp.status_code}). {detail}".strip()
        else:
            friendly = f"Erro inesperado do Gateway (HTTP {resp.status_code}). {detail}".strip()

        return HTMLResponse(
            content=_render_page(
                team_id=team_id,
                user_id=user_id,
                text=text,
                error_message=friendly,
            ),
            status_code=resp.status_code,
        )

    return app


app = create_office_app()
