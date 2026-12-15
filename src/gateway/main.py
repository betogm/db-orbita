from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI

from src.gateway.auth import TenantContext, get_db, get_tenant_context, resolve_team_or_forbid
from src.gateway.config import GatewaySettings
from src.gateway.db import GatewayDB
from src.gateway.providers import ProviderRegistry
from src.gateway.router import select_model
from src.gateway.schemas import (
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
        "description": "Inferência governada com roteamento custo × complexidade.",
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

    @app.post(
        "/v1/completions",
        response_model=CompletionResponse,
        tags=["Completions"],
        summary="Executa inferência roteada entre orbita-fast e orbita-reasoning",
        responses={
            401: {"model": ErrorResponse, "description": "X-API-Key ausente ou inválida."},
            403: {"model": ErrorResponse, "description": "Equipe não pertence ao tenant autenticado."},
        },
    )
    def create_completion(
        payload: CompletionRequest,
        tenant: Annotated[TenantContext, Depends(get_tenant_context)],
        database: Annotated[GatewayDB, Depends(get_db)],
    ) -> CompletionResponse:
        team = resolve_team_or_forbid(database, tenant.tenant_id, payload.team_id)

        decision = select_model(
            prompt=payload.prompt,
            task_type=payload.task_type,
            length_threshold=cfg.prompt_length_threshold,
        )
        provider = providers.get(decision.model)
        result = provider.generate(prompt=payload.prompt, task_type=payload.task_type)

        return CompletionResponse(
            request_id=str(uuid.uuid4()),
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
        )

    return app


app = create_app()
