import pytest
from pydantic import ValidationError

from src.gateway.schemas import CompletionRequest


def test_completion_request_valid() -> None:
    req = CompletionRequest(
        team_id="engenharia",
        user_id="ana@vertice.com.br",
        prompt="Resuma este texto curto.",
        task_type="meeting_summary",
    )
    assert req.team_id == "engenharia"
    assert req.task_type == "meeting_summary"


def test_completion_request_rejects_empty_prompt() -> None:
    with pytest.raises(ValidationError):
        CompletionRequest(
            team_id="engenharia",
            user_id="ana@vertice.com.br",
            prompt="",
        )
