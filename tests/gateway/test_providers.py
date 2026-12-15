from src.gateway.config import DEFAULT_MODEL_PRICING
from src.gateway.providers import (
    ProviderRegistry,
    calculate_cost_usd,
)


def test_reasoning_costs_strictly_more_than_fast_for_same_tokens() -> None:
    fast_cost = calculate_cost_usd(500, 200, DEFAULT_MODEL_PRICING["orbita-fast"])
    reasoning_cost = calculate_cost_usd(500, 200, DEFAULT_MODEL_PRICING["orbita-reasoning"])
    assert reasoning_cost > fast_cost


def test_providers_are_deterministic() -> None:
    registry = ProviderRegistry()
    prompt = "Liste os próximos passos da reunião."

    r1 = registry.get("orbita-fast").generate(prompt, task_type="meeting_summary")
    r2 = registry.get("orbita-fast").generate(prompt, task_type="meeting_summary")

    assert r1 == r2
    assert r1.cost_usd > 0
    assert r1.input_tokens > 0
    assert r1.output_tokens > 0
