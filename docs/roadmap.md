# Roadmap de 12 Meses — Plataforma Órbita

**Objetivo estratégico:** evoluir a Órbita de uma plataforma interna operando na Vértice (1.200 pessoas) para um **produto B2B multi-tenant vendido a 20+ empresas em 12 meses**, operando com um **time técnico pequeno** (foco radical em alavancagem do Gateway compartilhado e entrega incremental validada por uso real).

---

## Visão Geral das Fases

```mermaid
flowchart LR
    F1["Fase 1 (Meses 1–3)\nFundação & Tração Interna\n(1 cliente: Vértice)"] --> F2["Fase 2 (Meses 4–6)\nProntidão Multi-Tenant\n& Piloto Externo (3–5 clientes)"]
    F2 --> F3["Fase 3 (Meses 7–9)\nEscala Comercial & Agentes\n(10–15 clientes)"]
    F3 --> F4["Fase 4 (Meses 10–12)\nProduto Enterprise\n(20+ clientes)"]
```

---

## Fase 1 — Meses 1 a 3: Fundação de Produção e Tração Interna (Vértice)

**Foco:** transformar o MVA em produção confiável dentro da Vértice (1.200 pessoas), provando ROI real em custo e produtividade antes de vender fora.

- **O que entra:**
  - **Gateway:** migração de SQLite para **PostgreSQL (com RLS desde o dia 1)**; integração de 2 provedores reais (1 modelo *fast/cheap* e 1 *reasoning/expensive*) com streaming (SSE) e fallback básico; alertas assíncronos de orçamento (Slack/e-mail em 80% e 100%).
  - **Identidade & Observabilidade:** SSO interno da Vértice (OIDC/Entra ID ou Google Workspace) e dashboards de consumo, latência e erro (OpenTelemetry).
  - **Órbita Office:** evolução do protótipo web para app interno com histórico por usuário, upload de PDF/DOCX e 3 fluxos validados (atas, revisão de textos/e-mails, triagem de contratos).
  - **Órbita Dev:** CLI empacotada + GitHub/GitLab Action para revisão automática de PRs passando 100% pelo Gateway.
  - **Evals:** ampliação da suíte para ~50 casos reais da Vértice rodando no CI antes de qualquer mudança de prompt/modelo.
- **O que fica de fora (de propósito):**
  - Self-service de onboarding para clientes externos e portal de billing/faturamento.
  - Agentes autônomos que executam código/commits no Órbita Dev.
  - RAG conectado a todo o SharePoint/Drive corporativo (evita atrasar o lançamento por complexidade de ACLs).
- **Critério de saída da Fase 1:** `>= 35%` de adoção semanal na Vértice, zero incidentes de vazamento de PII e economia mensurável `>= 30%` via roteamento `fast` vs `reasoning`.

---

## Fase 2 — Meses 4 a 6: Prontidão Multi-Tenant e Piloto Externo (3 a 5 clientes)

**Foco:** fechar as lacunas de segurança, isolamento e governança exigidas por times de InfoSec/Compras de empresas clientes e rodar pilotos pagos com 3 a 5 clientes design partners.

- **O que entra:**
  - **Multi-Tenancy & Segurança:** SSO/OIDC configurável por cliente, RBAC (Admin do cliente, Gestor de equipe, Usuário), portal administrativo básico para o cliente gerenciar suas equipes, limites de orçamento e chaves.
  - **Gateway & DLP:** DLP configurável por tenant (CPF, CNPJ, e-mail, telefone, cartões e detecção de segredos de código) com opção *redact* ou *block*; ledger de orçamento com Redis para evitar *overshoot* sob concorrência.
  - **Auditoria:** exportação CSV/JSON e retenção configurável por cliente; relatório mensal de uso e custo por equipe para faturamento.
  - **Office & Dev:** customização leve de templates por tenant no Office; extensão leve de IDE (VS Code) no Dev consumindo o mesmo Gateway.
  - **Evals:** introdução de **LLM-as-a-Judge** em amostragem anonimizada de produção + botão de feedback (`útil / não útil`) nas duas frentes.
- **O que fica de fora (de propósito):**
  - Marketplace de plugins/agentes de terceiros.
  - Deploy *on-premise* ou VPC dedicada por cliente (todos os pilotos rodam no SaaS multi-tenant gerenciado).
  - Fine-tuning de modelos proprietários por cliente.
- **Critério de saída da Fase 2:** 3+ clientes externos ativos em produção, aprovação em questionários de segurança (InfoSec/LGPD) e testes automatizados de isolamento multi-tenant passando em 100% dos deploys.

---

## Fase 3 — Meses 7 a 9: Escala Comercial, RAG Corporativo e Agentes no Dev (10 a 15 clientes)

**Foco:** aumentar retenção e ticket médio (expansão de valor real em Office e Dev) e reduzir custo operacional de onboarding para o time pequeno dar conta de 10+ clientes.

- **O que entra:**
  - **Órbita Office (RAG com governança):** conectores gerenciados para Google Drive / SharePoint / Confluence com **isolamento de índice por tenant** e respeito estrito às permissões originais do documento (ACL).
  - **Órbita Dev (Agentes em sandbox):** agentes de código capazes de rodar testes/lint em **containers efêmeros isolados por execução**, propor patches em PRs e respeitar teto de custo por execução de agente (*step budget*).
  - **Gateway:** roteamento inteligente com cache semântico (reduzindo custo em consultas recorrentes), suporte a *BYOK* (*Bring Your Own Key* — cliente usa sua própria conta OpenAI/Vertex/Bedrock quando exigir contrato direto) e políticas de residência de dados (região BR/US).
  - **Operação & Compliance:** pipeline de auditoria assíncrono (append-only WORM) com integração SIEM (Datadog/Splunk/Sentinel) e automação de onboarding de novos tenants em `< 15 minutos`.
- **O que fica de fora (de propósito):**
  - Suporte a modelos *self-hosted* gerenciados pela Vértice (alto custo operacional de GPU para um time pequeno antes de ter demanda Enterprise que pague a conta).
  - Customizações sob medida (*forks*) por cliente — toda feature entra via configuração de tenant.
- **Critério de saída da Fase 3:** 10+ clientes pagantes, onboarding sem intervenção de engenharia em `< 1 dia` e margem bruta saudável com monitoramento automático de custo por tenant.

---

## Fase 4 — Meses 10 a 12: Produto Enterprise e Escala (20+ clientes)

**Foco:** consolidar a Órbita como produto B2B maduro, previsível e auditável, pronto para escalar vendas sem multiplicar o tamanho do time técnico.

- **O que entra:**
  - **Enterprise Readiness:** certificação/prontidão **SOC 2 Type I / ISO 27001**, opção de **banco/schema dedicado** ou plano de dados isolado (*hybrid data plane*) para grandes contas altamente reguladas.
  - **FinOps & Billing:** faturamento automatizado por assento + consumo excedente (*usage-based*), simulação de impacto de custo antes de trocar modelos padrão e relatórios executivos de ROI por área.
  - **Qualidade & Catálogo:** *shadow testing* automatizado no Gateway para testar novos modelos de mercado contra o tráfego real (anonimizado) e a suíte de evals antes de liberar aos clientes.
  - **Office & Dev:** biblioteca de fluxos/agentes reutilizáveis administrados pelo próprio cliente (*no-code* para Office, *workflows* de repositório para Dev).
- **O que fica de fora (pós-12 meses):**
  - Treinamento de modelos fundacionais próprios.
  - Ecossistema aberto de desenvolvedores externos / loja pública de apps.

---

## O que faria mudar a ordem do Roadmap?

Um roadmap de 12 meses em IA não pode ser rígido. Como Tech Lead, eu reordenaria as fases imediatamente diante dos seguintes **gatilhos objetivos**:

| Gatilho / Evidência real | Como a ordem muda |
| :--- | :--- |
| **1. Demanda comercial concentrada em apenas uma frente** (ex.: 80% dos prospects querem comprar só o **Gateway** ou só o **Dev** primeiro) | Antecipar o empacotamento standalone da frente vencedora (ex.: *BYOK* + SIEM no Gateway na Fase 2) e postergar RAG do Office para a Fase 4. |
| **2. Bloqueio recorrente de InfoSec/Jurídico por residência de dados ou *BYOK*** nos primeiros 3 prospects | Puxar **BYOK** e seleção de região/provedor por tenant da Fase 3 para a **Fase 2**, antes de investir na extensão de IDE ou templates extras. |
| **3. Estouro de custo de IA na Vértice** (uso interno acima do previsto pressionando margem antes do piloto externo) | Antecipar **cache semântico**, limites por usuário (além de equipe) e otimização do roteador já na **Fase 1/2**, segurando novas features de produto até estabilizar o custo unitário. |
| **4. Incidente de segurança ou falso negativo relevante em PII/DLP** | Parar novas features de Office/Dev e priorizar imediatamente o pipeline **DLP em camadas** (Presidio + detecção de segredos + modo *block*) e testes adversariais na suíte de evals. |
| **5. Baixa adoção interna na Vértice (`< 20%` no Mês 3)** | **Não abrir piloto externo na Fase 2** ainda — segurar a arquitetura multi-tenant comercial por 4–6 semanas para corrigir UX/valor percebido no Office e no Dev com usuários internos primeiro. |
| **6. Grande cliente âncora fechando contrato anual condicionando a RAG com SharePoint** | Puxar o conector de **RAG com ACL** da Fase 3 para a **Fase 2**, desde que o contrato financie o esforço e a solução permaneça multi-tenant (nunca código exclusivo de um cliente). |
