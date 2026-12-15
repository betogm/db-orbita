# Proposal

## Why

A plataforma Órbita precisa de uma camada única de acesso a modelos de IA (Órbita Gateway) que permita atender múltiplos clientes (tenants) com isolamento estrito de dados e otimização de custo/latência via roteamento inteligente entre modelos. Sem esse núcleo, as frentes Office e Dev não têm onde se apoiar de forma governada nem é possível evoluir a Órbita de uso interno (Vértice) para produto multi-tenant.

## What Changes

- Criação do serviço HTTP FastAPI do **Órbita Gateway** com endpoint principal de inferência (`POST /v1/completions`) e consulta de saúde (`GET /health`).
- Implementação de **isolamento multi-tenant** para pelo menos dois clientes (`vertice` e `acme`), autenticados via API key / cabeçalho de tenant, com segregação lógica rígida no SQLite e nos contextos de execução.
- Implementação do **roteador de modelos** baseado em custo vs. complexidade da requisição, selecionando entre dois provedores simulados determinísticos: `orbita-fast` (rápido e barato) e `orbita-reasoning` (mais caro, voltado a raciocínio complexo).
- Estruturação de uma interface plugável `ModelProvider` para permitir substituição futura por provedores reais (OpenAI, Anthropic, Vertex AI) sem alterar o núcleo do Gateway.

### Non-Goals (Fora de escopo nesta change)

- Controle de orçamento mensal (aviso/bloqueio), trilha de auditoria e mascaramento de PII (CPF/e-mail) — serão especificados e implementados na change `02-gateway-governance`.
- Protótipos de interface/CLI das frentes Office e Dev — change `03-prototypes-office-dev`.
- Integração com LLMs externos via internet ou SSO/OAuth2 corporativo (fora do MVA).

## Capabilities

### New Capabilities
- `tenant-isolation`: Autenticação por tenant/equipe/usuário e isolamento estrito de dados e configurações entre clientes distintos.
- `model-routing`: Classificação de complexidade da requisição e seleção determinística entre modelo rápido/econômico (`orbita-fast`) e modelo de raciocínio/custo maior (`orbita-reasoning`), com cálculo de tokens e custo.

### Modified Capabilities
<!-- Nenhuma capability existente modificada -->

## Impact

- Novos módulos em `src/gateway/` (API FastAPI, autenticação/contexto de tenant, roteador, provedores simulados, camada SQLite).
- Nova suíte de testes automatizados em `tests/gateway/` cobrindo isolamento entre tenants e regras de roteamento.
- Contrato HTTP `/v1/completions` que servirá de base para `02-gateway-governance` e para os protótipos Office e Dev.
