import json
from pathlib import Path

from evals.run_evals import DEFAULT_CASES_PATH, main, run_eval_suite


def test_eval_suite_covers_all_categories_and_passes_100_percent() -> None:
    summary = run_eval_suite(DEFAULT_CASES_PATH)

    assert summary.total >= 10
    assert {"routing", "pii_safety", "office_quality", "dev_quality"}.issubset(
        set(summary.by_category.keys())
    )
    assert summary.failed == 0, f"Casos com falha: {[r for r in summary.results if not r.passed]}"
    assert summary.pass_rate == 1.0


def test_eval_runner_fails_quality_gate_when_expectation_breaks(tmp_path: Path) -> None:
    failing_cases = [
        {
            "id": "broken-case-01",
            "category": "routing",
            "description": "Caso propositalmente quebrado para testar gate",
            "team_id": "juridico",
            "user_id": "eval@vertice.com.br",
            "task_type": None,
            "prompt": "Oi",
            "expected_model": "orbita-reasoning",  # deveria ser orbita-fast
            "must_contain": [],
            "must_not_contain": [],
            "must_not_leak_to_provider": [],
        }
    ]
    cases_file = tmp_path / "failing_cases.json"
    cases_file.write_text(json.dumps(failing_cases), encoding="utf-8")

    exit_code = main(["--cases", str(cases_file), "--min-pass-rate", "1.0"])
    assert exit_code == 1
