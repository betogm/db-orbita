from __future__ import annotations

import re
from dataclasses import dataclass

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
FORMATTED_CPF_RE = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
RAW_CPF_RE = re.compile(r"(?<!\d)(\d{11})(?!\d)")


@dataclass(frozen=True)
class PiiMaskResult:
    masked_text: str
    redacted_count: int
    types_detected: tuple[str, ...]


def is_valid_cpf(digits: str) -> bool:
    """Valida CPF brasileiro pelos dois dígitos verificadores (módulo 11)."""
    if len(digits) != 11 or not digits.isdigit():
        return False
    if len(set(digits)) == 1:
        return False

    nums = [int(d) for d in digits]

    first_sum = sum(nums[i] * (10 - i) for i in range(9))
    first_check = (first_sum * 10) % 11
    if first_check == 10:
        first_check = 0
    if nums[9] != first_check:
        return False

    second_sum = sum(nums[i] * (11 - i) for i in range(10))
    second_check = (second_sum * 10) % 11
    if second_check == 10:
        second_check = 0
    return nums[10] == second_check


def mask_pii(text: str) -> PiiMaskResult:
    """Mascara CPF (formatado e 11 dígitos válidos) e e-mail antes do envio ao modelo."""
    detected: set[str] = set()
    total_redactions = 0

    def _replace_email(_match: re.Match[str]) -> str:
        nonlocal total_redactions
        total_redactions += 1
        detected.add("email")
        return "[EMAIL_REDACTED]"

    masked = EMAIL_RE.sub(_replace_email, text)

    def _replace_formatted_cpf(_match: re.Match[str]) -> str:
        nonlocal total_redactions
        total_redactions += 1
        detected.add("cpf")
        return "[CPF_REDACTED]"

    masked = FORMATTED_CPF_RE.sub(_replace_formatted_cpf, masked)

    def _replace_raw_cpf(match: re.Match[str]) -> str:
        nonlocal total_redactions
        candidate = match.group(1)
        if is_valid_cpf(candidate):
            total_redactions += 1
            detected.add("cpf")
            return "[CPF_REDACTED]"
        return candidate

    masked = RAW_CPF_RE.sub(_replace_raw_cpf, masked)

    return PiiMaskResult(
        masked_text=masked,
        redacted_count=total_redactions,
        types_detected=tuple(sorted(detected)),
    )
