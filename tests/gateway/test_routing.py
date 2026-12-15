from src.gateway.router import select_model


def test_short_simple_prompt_routes_to_fast() -> None:
    decision = select_model("Resuma este e-mail em 3 tópicos.")
    assert decision.model == "orbita-fast"
    assert decision.reason == "default_fast_low_complexity"


def test_complex_task_type_routes_to_reasoning() -> None:
    decision = select_model("Revise este trecho.", task_type="code_review")
    assert decision.model == "orbita-reasoning"
    assert decision.reason == "complex_task_type"


def test_complexity_signals_in_prompt_route_to_reasoning() -> None:
    diff_prompt = "diff --git a/app.py b/app.py\n@@ -1,2 +1,2 @@\n-x=1\n+x=2"
    decision = select_model(diff_prompt)
    assert decision.model == "orbita-reasoning"
    assert decision.reason == "complexity_signals"


def test_long_prompt_routes_to_reasoning() -> None:
    long_prompt = "a" * 400
    decision = select_model(long_prompt)
    assert decision.model == "orbita-reasoning"
    assert decision.reason == "prompt_length_threshold"
