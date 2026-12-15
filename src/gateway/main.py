from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Response, status

from src.gateway.auth import TenantContext, get_db, get_tenant_context, resolve_team_or_forbid
from src.gateway.config import GatewaySettings
from src.gateway.db import AuditLogRecord, GatewayDB
from src.gateway.governance import (
    build_budget_warning,
    compute_budget_snapshot,
    current_year_month,
    estimate_min_request_cost_usd,
    is_budget_blocked,
    utc_now_iso,
)
from src.gateway.pii import mask_pii
from src.gateway.providers import ProviderRegistry
from src.gateway.router import select_model
from src.gateway.schemas import (
    AuditLogEntry,
    BudgetStatusResponse,
    CompletionRequest,
    CompletionResponse,
    ErrorResponse,
    HealthResponse,
    TeamInfo,
    UsageInfo,
)

OPENAPI_TAGS = [
    {
        "name": "Health",
        "description": "Verificação de saúde e disponibilidade do Órbita Gateway.",
    },
    {
        "name": "Tenants",
        "description": "Recursos isolados por cliente (tenant), autenticados via X-API-Key.",
    },
    {
        "name": "Completions",
        "description": "Inferência governada com mascaramento de PII, roteamento e controle de orçamento.",
    },
    {
        "name": "Governance",
        "description": "Consulta de orçamento mensal por equipe e trilha de auditoria isolada por tenant.",
    },
]


def create_app(settings: GatewaySettings | None = None) -> FastAPI:
    cfg = settings or GatewaySettings()
    db = GatewayDB(cfg.db_path)
    db.init_schema()
    if cfg.seed_demo_data:
        db.seed_demo_data()

    providers = ProviderRegistry(cfg.model_pricing)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        db.close()

    app = FastAPI(
        title="Órbita Gateway",
        version="0.1.0",
        description=(
            "Camada única de acesso a modelos de IA com isolamento multi-tenant, "
            "roteamento custo × complexidade e governança.\n\n"
            "**Chaves de demonstração:** `orbita-vertice-key` (tenant `vertice`) e "
            "`orbita-acme-key` (tenant `acme`). Clique em **Authorize** acima para autenticar."
        ),
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
    )
    app.state.settings = cfg
    app.state.db = db
    app.state.providers = providers

    @app.get(
        "/health",
        response_model=HealthResponse,
        tags=["Health"],
        summary="Verifica saúde do serviço",
    )
    def health() -> HealthResponse:
        return HealthResponse()

    @app.get(
        "/v1/teams",
        response_model=list[TeamInfo],
        tags=["Tenants"],
        summary="Lista equipes do tenant autenticado",
        responses={
            401: {"model": ErrorResponse, "description": "X-API-Key ausente ou inválida."},
        },
    )
    def list_teams(
        tenant: Annotated[TenantContext, Depends(get_tenant_context)],
        database: Annotated[GatewayDB, Depends(get_db)],
    ) -> list[TeamInfo]:
        teams = database.list_teams(tenant_id=tenant.tenant_id)
        return [
            TeamInfo(
                id=t.id,
                tenant_id=t.tenant_id,
                name=t.name,
                monthly_budget_usd=t.monthly_budget_usd,
                warning_threshold=t.warning_threshold,
            )
            for t in teams
        ]

    @app.get(
        "/v1/teams/{team_id}/budget",
        response_model=BudgetStatusResponse,
        tags=["Governance"],
        summary="Consulta o orçamento mensal e consumo da equipe",
        responses={
            401: {"model": ErrorResponse, "description": "X-API-Key ausente ou inválida."},
            403: {"model": ErrorResponse, "description": "Equipe não pertence ao tenant autenticado."},
        },
    )
    def get_team_budget(
        team_id: str,
        tenant: Annotated[TenantContext, Depends(get_tenant_context)],
        database: Annotated[GatewayDB, Depends(get_db)],
    ) -> BudgetStatusResponse:
        team = resolve_team_or_forbid(database, tenant.tenant_id, team_id)
        ym = current_year_month()
        spent = database.get_monthly_spend(tenant.tenant_id, team.id, ym)
        snap = compute_budget_snapshot(team=team, spent_usd=spent, year_month=ym)
        return BudgetStatusResponse(
            tenant_id=snap.tenant_id,
            team_id=snap.team_id,
            year_month=snap.year_month,
            monthly_budget_usd=snap.monthly_budget_usd,
            warning_threshold=snap.warning_threshold,
            spent_usd=snap.spent_usd,
            remaining_usd=snap.remaining_usd,
            utilization_pct=snap.utilization_pct,
            status=snap.status,
        )

    @app.get(
        "/v1/audit",
        response_model=list[AuditLogEntry],
        tags=["Governance"],
        summary="Lista a trilha de auditoria do tenant autenticado",
        responses={
            401: {"model": ErrorResponse, "description": "X-API-Key ausente ou inválida."},
            403: {"model": ErrorResponse, "description": "Equipe filtrada não pertence ao tenant."},
        },
    )
    def list_audit_logs(
        tenant: Annotated[TenantContext, Depends(get_tenant_context)],
        database: Annotated[GatewayDB, Depends(get_db)],
        team_id: Annotated[str | None, Query(description="Filtro opcional por equipe")] = None,
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
    ) -> list[AuditLogEntry]:
        if team_id is not None:
            resolve_team_or_forbid(database, tenant.tenant_id, team_id)
        records = database.list_audit_logs(
            tenant_id=tenant.tenant_id,
            team_id=team_id,
            limit=limit,
        )
        return [
            AuditLogEntry(
                request_id=r.request_id,
                tenant_id=r.tenant_id,
                team_id=r.team_id,
                user_id=r.user_id,
                timestamp=r.timestamp,
                year_month=r.year_month,
                model=r.model,
                routing_reason=r.routing_reason,
                input_tokens=r.input_tokens,
                output_tokens=r.output_tokens,
                cost_usd=r.cost_usd,
                status=r.status,  # type: ignore[arg-type]
                pii_redacted_count=r.pii_redacted_count,
            )
            for r in records
        ]

    @app.post(
        "/v1/completions",
        response_model=CompletionResponse,
        tags=["Completions"],
        summary="Executa inferência roteada com mascaramento de PII, orçamento e auditoria",
        responses={
            401: {"model": ErrorResponse, "description": "X-API-Key ausente ou inválida."},
            403: {"model": ErrorResponse, "description": "Equipe não pertence ao tenant autenticado."},
            429: {"model": ErrorResponse, "description": "Orçamento mensal da equipe excedido."},
        },
    )
    def create_completion(
        payload: CompletionRequest,
        response: Response,
        tenant: Annotated[TenantContext, Depends(get_tenant_context)],
        database: Annotated[GatewayDB, Depends(get_db)],
    ) -> CompletionResponse:
        team = resolve_team_or_forbid(database, tenant.tenant_id, payload.team_id)

        # 1. Mascaramento de PII ANTES de rotear ou chamar qualquer modelo
        pii_result = mask_pii(payload.prompt)
        sanitized_prompt = pii_result.masked_text

        # 2. Roteamento custo x complexidade
        decision = select_model(
            prompt=sanitized_prompt,
            task_type=payload.task_type,
            length_threshold=cfg.prompt_length_threshold,
        )

        # 3. Pré-checagem de orçamento mensal por equipe
        request_id = str(uuid.uuid4())
        timestamp = utc_now_iso()
        ym = current_year_month()
        current_spend = database.get_monthly_spend(tenant.tenant_id, team.id, ym)
        min_est_cost = estimate_min_request_cost_usd(
            prompt=sanitized_prompt,
            pricing=cfg.model_pricing[decision.model],
        )

        if is_budget_blocked(team, current_spend, min_est_cost):
            database.insert_audit_log(
                AuditLogRecord(
                    request_id=request_id,
                    tenant_id=tenant.tenant_id,
                    team_id=team.id,
                    user_id=payload.user_id,
                    timestamp=timestamp,
                    year_month=ym,
                    model=decision.model,
                    routing_reason=decision.reason,
                    input_tokens=0,
                    output_tokens=0,
                    cost_usd=0.0,
                    status="blocked_budget",
                    pii_redacted_count=pii_result.redacted_count,
                )
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Orçamento mensal da equipe '{team.id}' excedido "
                    f"(${current_spend:.4f} / ${team.monthly_budget_usd:.2f})."
                ),
            )

        # 4. Invocação do provedor de modelo com prompt mascarado
        provider = app.state.providers.get(decision.model)
        result = provider.generate(prompt=sanitized_prompt, task_type=payload.task_type)

        # 5. Persistência na trilha de auditoria imutável
        database.insert_audit_log(
            AuditLogRecord(
                request_id=request_id,
                tenant_id=tenant.tenant_id,
                team_id=team.id,
                user_id=payload.user_id,
                timestamp=timestamp,
                year_month=ym,
                model=result.model,
                routing_reason=decision.reason,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                cost_usd=result.cost_usd,
                status="completed",
                pii_redacted_count=pii_result.redacted_count,
            )
        )

        # 6. Pós-checagem de aviso de orçamento (>= warning_threshold)
        new_spend = current_spend + result.cost_usd
        warning = build_budget_warning(team, new_spend)
        warning_msg: str | None = None
        if warning is not None:
            warning_msg, warning_header = warning
            response.headers["X-Orbita-Budget-Warning"] = warning_header

        return CompletionResponse(
            request_id=request_id,
            tenant_id=tenant.tenant_id,
            team_id=team.id,
            user_id=payload.user_id,
            model=result.model,
            routing_reason=decision.reason,
            content=result.content,
            usage=UsageInfo(
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                total_tokens=result.input_tokens + result.output_tokens,
            ),
            cost_usd=result.cost_usd,
            latency_ms=result.latency_ms,
            budget_warning=warning_msg,
            pii_redacted_count=pii_result.redacted_count,
            pii_types_detected=list(pii_result.types_detected),
        )

    return app


app = create_app()
