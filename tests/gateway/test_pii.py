from fastapi.testclient import TestClient

from src.gateway.config import GatewaySettings
from src.gateway.main import create_app
from src.gateway.pii import is_valid_cpf, mask_pii
from src.gateway.providers import ProviderRegistry, ProviderResult


def test_is_valid_cpf_checks_digits_and_repeated_sequences() -> None:
    assert is_valid_cpf("52998224725") is True
    assert is_valid_cpf("11144477735") is True
    assert is_valid_cpf("52998224726") is False  # dígito verificador inválido
    assert is_valid_cpf("11111111111") is False  # sequência repetida
    assert is_valid_cpf("1234567890") is False  # menos de 11 dígitos


def test_mask_pii_masks_formatted_cpf_and_email() -> None:
    text = "Cliente CPF 123.456.789-09, contato joao.silva@empresa.com.br."
    result = mask_pii(text)

    assert "[CPF_REDACTED]" in result.masked_text
    assert "[EMAIL_REDACTED]" in result.masked_text
    assert "123.456.789-09" not in result.masked_text
    assert "joao.silva@empresa.com.br" not in result.masked_text
    assert result.redacted_count == 2
    assert result.types_detected == ("cpf", "email")


def test_mask_pii_masks_valid_raw_cpf_and_preserves_non_cpf_11_digits() -> None:
    # 52998224725 é CPF válido; 99999999991 tem dígitos verificadores inválidos (protocolo)
    text = "Titular 52998224725 abriu protocolo 99999999991."
    result = mask_pii(text)

    assert "[CPF_REDACTED]" in result.masked_text
    assert "52998224725" not in result.masked_text
    assert "99999999991" in result.masked_text
    assert result.redacted_count == 1
    assert result.types_detected == ("cpf",)


def test_mask_pii_leaves_clean_text_unchanged() -> None:
    text = "Resuma os principais marcos do projeto Órbita."
    result = mask_pii(text)

    assert result.masked_text == text
    assert result.redacted_count == 0
    assert result.types_detected == ()


def test_provider_never_receives_raw_pii() -> None:
    app = create_app(GatewaySettings(db_path=":memory:", seed_demo_data=True))
    captured_prompts: list[str] = []

    real_registry: ProviderRegistry = app.state.providers

    class SpyRegistry:
        def get(self, model_name: str):
            real_provider = real_registry.get(model_name)  # type: ignore[arg-type]

            class SpyProvider:
                def generate(self, prompt: str, task_type: str | None = None) -> ProviderResult:
                    captured_prompts.append(prompt)
                    return real_provider.generate(prompt=prompt, task_type=task_type)

            return SpyProvider()

    app.state.providers = SpyRegistry()

    with TestClient(app) as client:
        resp = client.post(
            "/v1/completions",
            headers={"X-API-Key": "orbita-vertice-key"},
            json={
                "team_id": "juridico",
                "user_id": "carla@vertice.com.br",
                "prompt": "Favor contatar 529.982.247-25 via maria@cliente.com.br.",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["pii_redacted_count"] == 2
        assert body["pii_types_detected"] == ["cpf", "email"]

    assert len(captured_prompts) == 1
    assert "529.982.247-25" not in captured_prompts[0]
    assert "maria@cliente.com.br" not in captured_prompts[0]
    assert "[CPF_REDACTED]" in captured_prompts[0]
    assert "[EMAIL_REDACTED]" in captured_prompts[0]
