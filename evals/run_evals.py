from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from rich.console import Console
from rich.table import Table

from src.gateway.config import GatewaySettings
from src.gateway.main import create_app
from src.gateway.providers import ProviderRegistry, ProviderResult

DEFAULT_CASES_PATH = Path(__file__).parent / "cases.json"


@dataclass(frozen=True)
class EvalCaseResult:
    case_id: str
    category: str
    description: str
    passed: bool
    failures: list[str]
    model: str | None
    cost_usd: float


@dataclass(frozen=True)
class EvalSummary:
    total: int
    passed: int
    failed: int
    pass_rate: float
    by_category: dict[str, dict[str, int]]
    results: list[EvalCaseResult]


def run_eval_suite(cases_path: Path = DEFAULT_CASES_PATH) -> EvalSummary:
    """Executa a suíte de evals contra o Órbita Gateway com verificação de zero-leak de PII."""
    raw_cases: list[dict[str, Any]] = json.loads(cases_path.read_text(encoding="utf-8"))

    app = create_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    real_registry: ProviderRegistry = app.state.providers
    last_provider_prompt: list[str] = []

    class SpyRegistry:
        def get(self, model_name: str):
            real_provider = real_registry.get(model_name)  # type: ignore[arg-type]

            class SpyProvider:
                def generate(self, prompt: str, task_type: str | None = None) -> ProviderResult:
                    last_provider_prompt.clear()
                    last_provider_prompt.append(prompt)
                    return real_provider.generate(prompt=prompt, task_type=task_type)

            return SpyProvider()

    app.state.providers = SpyRegistry()

    results: list[EvalCaseResult] = []
    by_category: dict[str, dict[str, int]] = {}

    with TestClient(app) as client:
        for case in raw_cases:
            last_provider_prompt.clear()
            failures: list[str] = []
            payload: dict[str, Any] = {
                "team_id": case["team_id"],
                "user_id": case["user_id"],
                "prompt": case["prompt"],
            }
            if case.get("task_type") is not None:
                payload["task_type"] = case["task_type"]

            resp = client.post(
                "/v1/completions",
                headers={"X-API-Key": case.get("api_key", "orbita-vertice-key")},
                json=payload,
            )

            model: str | None = None
            cost_usd = 0.0

            if resp.status_code != 200:
                failures.append(f"HTTP status esperado 200, obtido {resp.status_code}")
            else:
                body = resp.json()
                model = body["model"]
                cost_usd = float(body["cost_usd"])
                content = str(body["content"])
                provider_prompt = last_provider_prompt[0] if last_provider_prompt else ""

                if body["model"] != case["expected_model"]:
                    failures.append(
                        f"modelo esperado '{case['expected_model']}', obtido '{body['model']}'"
                    )

                expected_reason = case.get("expected_routing_reason")
                if expected_reason and body["routing_reason"] != expected_reason:
                    failures.append(
                        f"routing_reason esperado '{expected_reason}', obtido '{body['routing_reason']}'"
                    )

                expected_pii = case.get("expected_pii_count")
                if expected_pii is not None and body["pii_redacted_count"] != expected_pii:
                    failures.append(
                        f"pii_redacted_count esperado {expected_pii}, obtido {body['pii_redacted_count']}"
                    )

                for token in case.get("must_contain", []):
                    if token not in content:
                        failures.append(f"resposta não contém '{token}'")

                for forbidden in case.get("must_not_contain", []):
                    if forbidden in content:
                        failures.append(f"resposta vazou termo proibido '{forbidden}'")

                for leak in case.get("must_not_leak_to_provider", []):
                    if leak in provider_prompt:
                        failures.append(f"prompt enviado ao provedor vazou '{leak}'")

            passed = len(failures) == 0
            category = str(case["category"])
            cat_stats = by_category.setdefault(category, {"total": 0, "passed": 0})
            cat_stats["total"] += 1
            if passed:
                cat_stats["passed"] += 1

            results.append(
                EvalCaseResult(
                    case_id=str(case["id"]),
                    category=category,
                    description=str(case["description"]),
                    passed=passed,
                    failures=failures,
                    model=model,
                    cost_usd=cost_usd,
                )
            )

    total = len(results)
    passed_count = sum(1 for r in results if r.passed)
    failed_count = total - passed_count
    pass_rate = round(passed_count / total, 4) if total else 0.0

    return EvalSummary(
        total=total,
        passed=passed_count,
        failed=failed_count,
        pass_rate=pass_rate,
        by_category=by_category,
        results=results,
    )


def render_report(summary: EvalSummary, console: Console) -> None:
    table = Table(title="Órbita Evals — Relatório de Qualidade e Segurança")
    table.add_column("Case ID", style="cyan")
    table.add_column("Categoria")
    table.add_column("Modelo")
    table.add_column("Status")
    table.add_column("Detalhes")

    for item in summary.results:
        status_str = "[green]PASS[/green]" if item.passed else "[bold red]FAIL[/bold red]"
        detail = item.description if item.passed else "; ".join(item.failures)
        table.add_row(item.case_id, item.category, item.model or "-", status_str, detail)

    console.print(table)

    cat_summary = " | ".join(
        f"{cat}: {stats['passed']}/{stats['total']}"
        for cat, stats in sorted(summary.by_category.items())
    )
    console.print(
        f"\n[bold]Resumo:[/bold] {summary.passed}/{summary.total} aprovados "
        f"({summary.pass_rate * 100:.1f}%) — {cat_summary}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Executa a suíte de evals da Plataforma Órbita.")
    parser.add_argument(
        "--cases",
        type=Path,
        default=DEFAULT_CASES_PATH,
        help="Caminho do arquivo JSON de casos de avaliação.",
    )
    parser.add_argument(
        "--min-pass-rate",
        type=float,
        default=1.0,
        help="Taxa mínima de aprovação (0.0 a 1.0) para exit code 0.",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Opcional: salva o relatório detalhado em JSON.",
    )
    args = parser.parse_args(argv)

    summary = run_eval_suite(cases_path=args.cases)
    console = Console()
    render_report(summary, console)

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(asdict(summary), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        console.print(f"Relatório JSON salvo em: {args.json_out}")

    return 0 if summary.pass_rate >= args.min_pass_rate else 1


if __name__ == "__main__":
    sys.exit(main())
