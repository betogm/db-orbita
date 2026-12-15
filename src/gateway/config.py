from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ModelPricing:
    """Preço simulado em USD por 1.000 tokens."""

    input_per_1k_usd: float
    output_per_1k_usd: float


DEFAULT_MODEL_PRICING: dict[str, ModelPricing] = {
    "orbita-fast": ModelPricing(input_per_1k_usd=0.0005, output_per_1k_usd=0.0015),
    "orbita-reasoning": ModelPricing(input_per_1k_usd=0.0050, output_per_1k_usd=0.0150),
}


@dataclass(frozen=True)
class GatewaySettings:
    """Configurações do Órbita Gateway."""

    db_path: str = field(
        default_factory=lambda: os.getenv("ORBITA_DB_PATH", "data/orbita_gateway.db")
    )
    prompt_length_threshold: int = 400
    model_pricing: dict[str, ModelPricing] = field(
        default_factory=lambda: dict(DEFAULT_MODEL_PRICING)
    )
    seed_demo_data: bool = True
