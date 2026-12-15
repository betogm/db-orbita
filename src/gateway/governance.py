from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from src.gateway.config import ModelPricing
from src.gateway.db import TeamRecord
from src.gateway.providers import calculate_cost_usd, estimate_tokens

BudgetState = Literal["ok", "warning", "blocked"]


@dataclass(frozen=True)
class BudgetSnapshot:
    tenant_id: str
    team_id: str
    year_month: str
    monthly_budget_usd: float
    warning_threshold: float
    spent_usd: float
    remaining_usd: float
    utilization_pct: float
    status: BudgetState


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def current_year_month() -> str:
    return datetime.now(UTC).strftime("%Y-%m")


def estimate_min_request_cost_usd(prompt: str, pricing: ModelPricing) -> float:
    """Estimativa conservadora de custo mínimo antes da invocação do modelo."""
    input_tokens = estimate_tokens(prompt)
    return calculate_cost_usd(input_tokens=input_tokens, output_tokens=1, pricing=pricing)


def is_budget_blocked(team: TeamRecord, current_spend: float, estimated_min_cost: float) -> bool:
    if team.monthly_budget_usd <= 0:
        return True
    if current_spend >= team.monthly_budget_usd:
        return True
    return (current_spend + estimated_min_cost) > team.monthly_budget_usd


def build_budget_warning(team: TeamRecord, new_spend: float) -> tuple[str, str] | None:
    """Retorna (mensagem_json_pt_br, header_ascii) quando o gasto atinge o limiar de aviso."""
    if team.monthly_budget_usd <= 0:
        return None
    ratio = new_spend / team.monthly_budget_usd
    if ratio >= team.warning_threshold:
        pct = round(ratio * 100, 1)
        message = (
            f"Atenção: equipe '{team.id}' atingiu {pct}% do orçamento mensal "
            f"(${new_spend:.4f} / ${team.monthly_budget_usd:.2f})."
        )
        header_value = (
            f"team={team.id}; utilization_pct={pct}; "
            f"spent_usd={new_spend:.4f}; budget_usd={team.monthly_budget_usd:.2f}"
        )
        return message, header_value
    return None


def compute_budget_snapshot(
    team: TeamRecord,
    spent_usd: float,
    year_month: str,
) -> BudgetSnapshot:
    remaining = max(0.0, round(team.monthly_budget_usd - spent_usd, 8))
    if team.monthly_budget_usd <= 0:
        utilization = 100.0
        state: BudgetState = "blocked"
    else:
        ratio = spent_usd / team.monthly_budget_usd
        utilization = round(ratio * 100, 2)
        if ratio >= 1.0:
            state = "blocked"
        elif ratio >= team.warning_threshold:
            state = "warning"
        else:
            state = "ok"

    return BudgetSnapshot(
        tenant_id=team.tenant_id,
        team_id=team.id,
        year_month=year_month,
        monthly_budget_usd=team.monthly_budget_usd,
        warning_threshold=team.warning_threshold,
        spent_usd=round(spent_usd, 8),
        remaining_usd=remaining,
        utilization_pct=utilization,
        status=state,
    )
