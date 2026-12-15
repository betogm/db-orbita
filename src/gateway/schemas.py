from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ModelName = Literal["orbita-fast", "orbita-reasoning"]


class ErrorResponse(BaseModel):
    detail: str


class CompletionRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "team_id": "juridico",
                    "user_id": "carla@vertice.com.br",
                    "prompt": "Reescreva este aviso de forma cordial em 2 frases.",
                    "task_type": "meeting_summary",
                },
                {
                    "team_id": "engenharia",
                    "user_id": "dev@vertice.com.br",
                    "prompt": "diff --git a/auth.py b/auth.py\n@@ -1,2 +1,2 @@\n+token = input()",
                    "task_type": "code_review",
                },
            ]
        }
    )

    team_id: str = Field(..., min_length=1, max_length=64, description="ID da equipe dentro do tenant")
    user_id: str = Field(..., min_length=1, max_length=128, description="Identificador do usuário solicitante")
    prompt: str = Field(..., min_length=1, max_length=20000, description="Prompt enviado ao modelo")
    task_type: str | None = Field(
        default=None,
        max_length=64,
        description="Dica opcional do tipo de tarefa (ex: meeting_summary, code_review, architecture)",
    )


class UsageInfo(BaseModel):
    input_tokens: int = Field(..., ge=1)
    output_tokens: int = Field(..., ge=1)
    total_tokens: int = Field(..., ge=2)


class CompletionResponse(BaseModel):
    request_id: str
    tenant_id: str
    team_id: str
    user_id: str
    model: ModelName
    routing_reason: str
    content: str
    usage: UsageInfo
    cost_usd: float = Field(..., ge=0.0)
    latency_ms: int = Field(..., ge=0)


class TeamInfo(BaseModel):
    id: str
    tenant_id: str
    name: str
    monthly_budget_usd: float
    warning_threshold: float


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str = "orbita-gateway"
