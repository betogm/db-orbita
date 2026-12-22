# pii-masking Specification

## Purpose

Detectar e mascarar dados pessoais brasileiros (CPF formatado ou 11 dígitos com dígitos verificadores válidos e endereços de e-mail) antes de qualquer envio ao provedor de modelo de IA.

## Requirements

### Requirement: Mask CPF and e-mail before invoking model provider
The Gateway MUST scan every incoming `prompt` for Brazilian CPF numbers (both formatted `XXX.XXX.XXX-XX` and valid unformatted 11-digit CPFs) and e-mail addresses, replacing them with `[CPF_REDACTED]` and `[EMAIL_REDACTED]` respectively BEFORE passing the prompt to any `ModelProvider`.

#### Scenario: Formatted CPF and e-mail are masked before model invocation
- **WHEN** a user sends a prompt containing `"Cliente CPF 123.456.789-09, contato joao.silva@empresa.com.br"`
- **THEN** the prompt received by the `ModelProvider` contains `[CPF_REDACTED]` and `[EMAIL_REDACTED]` and contains NEITHER the raw CPF NOR the raw e-mail
- **AND** the response metadata reports `pii_redacted_count = 2` and `pii_types_detected = ["cpf", "email"]`

#### Scenario: Unformatted 11-digit valid CPF is masked while non-CPF 11-digit numbers are preserved
- **WHEN** a user sends a prompt containing a valid unformatted CPF (valid check digits) alongside a random 11-digit protocol number with invalid CPF check digits
- **THEN** the valid CPF is replaced with `[CPF_REDACTED]` and the non-CPF protocol number is preserved untouched

#### Scenario: Prompt without PII passes through unchanged
- **WHEN** a user sends a prompt with no CPF or e-mail
- **THEN** the prompt is forwarded unchanged to the `ModelProvider`, with `pii_redacted_count = 0` and `pii_types_detected = []`
