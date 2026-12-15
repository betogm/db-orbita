from __future__ import annotations

from dataclasses import dataclass

from src.gateway.schemas import ModelName

COMPLEX_TASK_TYPES: frozenset[str] = frozenset(
    {
        "code_review",
        "architecture",
        "root_cause",
        "contract_analysis",
    }
)

COMPLEXITY_SIGNALS: tuple[str, ...] = (
    "diff --git",
    "@@",
    "traceback",
    "analise criticamente",
    "compare trade-offs",
    "vulnerabilidade",
    "arquitetura",
)


@dataclass(frozen=True)
class RoutingDecision:
    model: ModelName
    reason: str


def select_model(
    prompt: str,
    task_type: str | None = None,
    length_threshold: int = 400,
) -> RoutingDecision:
    """Seleciona entre orbita-fast e orbita-reasoning por regra determinística."""
    normalized_task = task_type.strip().lower() if task_type else None
    if normalized_task and normalized_task in COMPLEX_TASK_TYPES:
        return RoutingDecision(model="orbita-reasoning", reason="complex_task_type")

    prompt_lower = prompt.lower()
    if any(signal in prompt_lower for signal in COMPLEXITY_SIGNALS):
        return RoutingDecision(model="orbita-reasoning", reason="complexity_signals")

    if len(prompt) >= length_threshold:
        return RoutingDecision(model="orbita-reasoning", reason="prompt_length_threshold")

    return RoutingDecision(model="orbita-fast", reason="default_fast_low_complexity")
