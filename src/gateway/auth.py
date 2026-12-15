from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from src.gateway.db import GatewayDB, TeamRecord


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    tenant_name: str


def get_db(request: Request) -> GatewayDB:
    return request.app.state.db


def get_tenant_context(
    db: Annotated[GatewayDB, Depends(get_db)],
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> TenantContext:
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cabeçalho X-API-Key ausente.",
        )

    tenant = db.get_tenant_by_api_key(x_api_key)
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-API-Key inválida.",
        )

    return TenantContext(tenant_id=tenant.id, tenant_name=tenant.name)


def resolve_team_or_forbid(db: GatewayDB, tenant_id: str, team_id: str) -> TeamRecord:
    """Garante que a equipe solicitada pertence estritamente ao tenant autenticado."""
    team = db.get_team(tenant_id=tenant_id, team_id=team_id)
    if team is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Equipe '{team_id}' não autorizada para o tenant '{tenant_id}'.",
        )
    return team
