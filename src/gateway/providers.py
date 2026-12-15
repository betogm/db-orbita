from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

from src.gateway.config import DEFAULT_MODEL_PRICING, ModelPricing
from src.gateway.schemas import ModelName


@dataclass(frozen=True)
class ProviderResult:
    model: ModelName
    content: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: int


class ModelProvider(Protocol):
    """Interface plugável para provedores de LLM (simulados ou reais)."""

    model_name: ModelName

    def generate(self, prompt: str, task_type: str | None = None) -> ProviderResult: ...


def estimate_tokens(text: str) -> int:
    """Estimativa determinística (~4 caracteres por token)."""
    return max(1, math.ceil(len(text) / 4))


def calculate_cost_usd(
    input_tokens: int,
    output_tokens: int,
    pricing: ModelPricing,
) -> float:
    cost = (input_tokens / 1000.0) * pricing.input_per_1k_usd + (
        output_tokens / 1000.0
    ) * pricing.output_per_1k_usd
    return round(cost, 8)


class SimulatedFastProvider:
    """Provedor simulado rápido e econômico para tarefas simples."""

    model_name: ModelName = "orbita-fast"

    def __init__(self, pricing: ModelPricing | None = None) -> None:
        self._pricing = pricing or DEFAULT_MODEL_PRICING["orbita-fast"]

    def generate(self, prompt: str, task_type: str | None = None) -> ProviderResult:
        snippet = " ".join(prompt.strip().split())[:140]
        if task_type == "meeting_summary":
            content = (
                "[orbita-fast] Resumo executivo:\n"
                f"- Contexto: {snippet}\n"
                "- Próximos passos: validar responsáveis e prazos com a equipe."
            )
        else:
            content = f"[orbita-fast] Resposta objetiva para: {snippet}"

        input_tokens = estimate_tokens(prompt)
        output_tokens = estimate_tokens(content)
        cost_usd = calculate_cost_usd(input_tokens, output_tokens, self._pricing)
        return ProviderResult(
            model=self.model_name,
            content=content,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost_usd,
            latency_ms=45,
        )


class SimulatedReasoningProvider:
    """Provedor simulado voltado a raciocínio complexo, código e textos longos."""

    model_name: ModelName = "orbita-reasoning"

    def __init__(self, pricing: ModelPricing | None = None) -> None:
        self._pricing = pricing or DEFAULT_MODEL_PRICING["orbita-reasoning"]

    def generate(self, prompt: str, task_type: str | None = None) -> ProviderResult:
        snippet = " ".join(prompt.strip().split())[:160]
        if task_type == "code_review" or "diff --git" in prompt:
            content = (
                "[orbita-reasoning] Revisão técnica do diff:\n"
                "1. Segurança: verifique validação de entrada, segredos e isolamento de tenant.\n"
                "2. Arquitetura: mantenha responsabilidades desacopladas e contratos explícitos.\n"
                "3. Testes: garanta cobertura para caminhos felizes e cenários de erro.\n"
                f"Trecho analisado: {snippet}"
            )
        elif task_type == "meeting_summary":
            content = (
                "[orbita-reasoning] Análise detalhada da ata/documento:\n"
                f"- Síntese: {snippet}\n"
                "- Riscos e pendências: revisar prazos críticos e aprovações pendentes.\n"
                "- Plano de ação: atribuir donos claros por entregável."
            )
        else:
            content = (
                "[orbita-reasoning] Análise estruturada:\n"
                f"- Premissa analisada: {snippet}\n"
                "- Recomendações: avaliar trade-offs de custo, segurança e escalabilidade."
            )

        input_tokens = estimate_tokens(prompt)
        output_tokens = estimate_tokens(content)
        cost_usd = calculate_cost_usd(input_tokens, output_tokens, self._pricing)
        return ProviderResult(
            model=self.model_name,
            content=content,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=cost_usd,
            latency_ms=220,
        )


class ProviderRegistry:
    """Registro de provedores de modelo disponíveis no Gateway."""

    def __init__(self, pricing_table: dict[str, ModelPricing] | None = None) -> None:
        pricing = pricing_table or DEFAULT_MODEL_PRICING
        self._providers: dict[ModelName, ModelProvider] = {
            "orbita-fast": SimulatedFastProvider(pricing["orbita-fast"]),
            "orbita-reasoning": SimulatedReasoningProvider(pricing["orbita-reasoning"]),
        }

    def get(self, model_name: ModelName) -> ModelProvider:
        return self._providers[model_name]
