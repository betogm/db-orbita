# Arquitetura da Plataforma Órbita

Este documento descreve a arquitetura completa da **Plataforma Órbita** (Gateway, Office e Dev), as principais decisões arquiteturais e seus trade-offs, o que foi mantido simples de propósito no **MVA** (1 cliente interno — Vértice) e o que deve ser reforçado ao escalar para **20 clientes externos**, com os sinais objetivos que indicam o momento da mudança.

---

## 1. Visão Geral da Arquitetura (Compartilhado vs. Específico)

A Órbita segue uma arquitetura em camadas com **fronteira HTTP explícita** entre as frentes de produto e o núcleo de governança. Nenhuma frente acessa modelos de IA diretamente — todo tráfego passa pelo **Órbita Gateway**.

```mermaid
flowchart TB
    subgraph OFFICE["Frente Específica: Órbita Office (Áreas Não Técnicas)"]
        O_UI["Web App / Chat Corporativo\n(MVA: FastAPI HTML :8001)"]
        O_TPL["Templates & Fluxos de Negócio\n(Atas, Jurídico, Financeiro, RH)"]
        O_RAG["Conectores & RAG Corporativo\n(Drive, SharePoint, ACL por documento)"]
        O_UI --> O_TPL
        O_TPL --> O_RAG
    end

    subgraph DEV["Frente Específica: Órbita Dev (Engenharia)"]
        D_CLI["CLI / Extensão IDE / Bot de PR\n(MVA: Typer + Rich CLI)"]
        D_CTX["Contexto de Código\n(git diff, AST, índice de repositório)"]
        D_SBX["Sandbox de Agentes\n(execução isolada de testes, lint e patches)"]
        D_CLI --> D_CTX
        D_CTX --> D_SBX
    end

    subgraph SHARED["Camada Compartilhada da Plataforma Órbita"]
        subgraph ID["Identidade & Multi-Tenancy"]
            IAM["Identidade & Acesso\n(MVA: X-API-Key -> Escala: SSO/OIDC + RBAC)"]
            TEN["Gestão de Clientes & Equipes\n(Isolamento estrito por tenant_id)"]
        end

        subgraph GW["Órbita Gateway (Camada Única de IA)"]
            PII["DLP / Mascaramento de PII\n(CPF + e-mail antes do modelo)"]
            RTR["Roteador Custo × Complexidade\n(fast/cheap vs reasoning/expensive + fallback)"]
            BDG["Orçamento & Quotas por Equipe\n(Aviso 80% / Bloqueio HTTP 429 em 100%)"]
            AUD["Trilha de Auditoria Imutável\n(quem, quando, modelo, custo, status, PII)"]
            PRV["Adapter de Provedores (ModelProvider)\n(MVA: simulados -> Escala: Gemini/OpenAI/Anthropic/Local)"]
            PII --> RTR --> BDG --> PRV
            BDG -.-> AUD
            PRV -.-> AUD
        end

        subgraph OBS["Observabilidade & FinOps"]
            TEL["Métricas, Logs Estruturados & Traces\n(latência p95, erro, custo/tenant, tokens)"]
            FIN["Alertas de Custo & Chargeback\n(webhooks Slack/e-mail + faturamento)"]
        end

        subgraph EVAL["Avaliação Contínua de Qualidade (Evals)"]
            GDS["Golden Datasets por Frente\n(MVA: evals/cases.json -> Escala: CI + Amostragem Prod)"]
            JDG["Avaliadores Automáticos\n(Rubricas determinísticas + LLM-as-a-Judge)"]
            GDS --> JDG
        end
    end

    O_UI -->|"HTTPS POST /v1/completions\n(X-API-Key / JWT)"| IAM
    D_CLI -->|"HTTPS POST /v1/completions\n(X-API-Key / JWT)"| IAM
    IAM --> TEN --> PII
    AUD --> TEL --> FIN
    PRV -.->|"Amostragem anonimizada"| GDS
```

### Divisão clara de responsabilidades

| Camada | O que é compartilhado pelas 3 frentes | O que é específico de cada frente |
| :--- | :--- | :--- |
| **Identidade & Clientes** | Autenticação de tenant, mapeamento de usuários/equipes, isolamento de dados e políticas por cliente. | Perfis funcionais (ex.: aprovação de PR no Dev vs. permissões de pastas/documentos no Office). |
| **Órbita Gateway** | Contrato único `/v1/completions`, mascaramento de PII, roteamento entre modelos, controle de orçamento, trilha de auditoria e abstração de provedores. | Metadados de tarefa (`task_type`: `meeting_summary` vs. `code_review`) e políticas de roteamento/prompting específicas. |
| **Observabilidade** | Telemetria padronizada por `request_id`, `tenant_id`, `team_id`, modelo, latência, tokens e custo USD. | Métricas de produto (ex.: tempo economizado em atas no Office; taxa de aceitação de sugestões de PR no Dev). |
| **Avaliação de Qualidade** | Infraestrutura de runner de evals, quality gate no CI e monitoramento de regressão ao trocar modelos. | Casos de teste e rubricas de domínio (fidelidade de resumo no Office vs. precisão de vulnerabilidades/código no Dev). |

---

## 2. Principais Decisões Arquiteturais e Trade-offs

| # | Decisão tomada | O que trocamos por ela (Trade-off) | Por que vale a pena agora |
| :-: | :--- | :--- | :--- |
| **D1** | **Monorepo com fronteira HTTP explícita** (`src/gateway`, `src/office`, `src/dev` sem imports cruzados) | Menos isolamento de pipeline de deploy independente do que 3 repositórios separados. | Time pequeno ganha velocidade máxima de iteração e setup em 1 comando, mantendo a extração para repos/linguagens separadas (ex.: extensão VS Code em TypeScript) trivial no futuro. |
| **D2** | **Isolamento lógico no SQLite via chave composta `(tenant_id, id)`** | Menor garantia de isolamento em profundidade do que PostgreSQL com Row-Level Security (RLS) ou banco dedicado por cliente; concorrência de escrita limitada a 1 processo. | Zero infraestrutura externa no MVA, testes determinísticos em `:memory:` em `< 2s` e modelo de dados já pronto para migração direta para PostgreSQL + RLS. |
| **D3** | **Orçamento calculado por agregação sobre `audit_logs` (`SUM(cost_usd)`)** | Em alto volume de escrita concorrente, somar a tabela de auditoria a cada request pode aumentar latência e sofrer *race conditions* sutis. | Elimina divergência (*drift*) entre saldo e auditoria no MVA — a trilha de auditoria é a fonte única de verdade. |
| **D4** | **Mascaramento determinístico de PII (regex + módulo 11 de CPF) antes do roteamento e do modelo** | Não detecta entidades ambíguas em linguagem natural (como nomes próprios ou endereços livres), que exigiriam NER/SLM. | Latência sub-milissegundo, custo zero, 100% determinístico e evita falsos positivos em números de protocolo de 11 dígitos graças à validação matemática de CPF. |
| **D5** | **Roteamento heurístico determinístico (`task_type` + sinais + tamanho)** | Menos flexível que um roteador baseado em classificador ML ou LLM pequeno. | Auditável, explicável para clientes (`routing_reason` explícito na resposta e auditoria), zero custo adicional e latência desprezível. |
| **D6** | **Interface plugável `ModelProvider` com provedores simulados offline no MVA** | Respostas do MVA não demonstram a riqueza semântica de um LLM frontier real. | Permite rodar toda a plataforma, 43 testes e 12 evals sem chaves pagas, sem flakiness de rede e com custo/tokens determinísticos — plugar Gemini/OpenAI/Anthropic exige apenas um novo adapter. |
| **D7** | **Spec-Driven Development (OpenSpec) antes do código** | Pequeno overhead inicial de escrita e validação de specs antes de codar. | Reduz retrabalho com IA, documenta invariantes de segurança/isolamento como contrato vivo e gera histórico auditável no Git. |

---

## 3. MVA (1 Cliente) vs. Escala (20 Clientes) — Quando Reforçar Cada Peça

A tabela abaixo lista o que foi **mantido simples de propósito no MVA** (Vértice interna), o que **reforçaria ao passar de 1 para 20 clientes externos** e **qual sinal objetivo indica que chegou a hora de investir** (evitando tanto *premature optimization* quanto dívida crítica).

| Componente | O que deixamos simples no MVA (1 cliente) | Como reforçar para 20 clientes | Sinal objetivo de que a hora chegou |
| :--- | :--- | :--- | :--- |
| **Banco de Dados & Isolamento Multi-Tenant** | SQLite único com filtro `WHERE tenant_id = ?` aplicado nos repositórios. | **PostgreSQL com Row-Level Security (RLS)** obrigatório por conexão (`SET app.tenant_id`), backups segregados e opção de *schema/DB dedicado* para clientes Enterprise regulados. | **Sinal:** fechamento do 2º cliente pagante externo (requisito contratual de isolamento em nível de banco), OU `SQLITE_BUSY` / p95 de escrita `> 50ms`, OU necessidade de escalar o Gateway para `>= 2` réplicas. |
| **Identidade & Autenticação** | `X-API-Key` estática por tenant no SQLite; `user_id` informado no payload. | **SSO Corporativo (OIDC / SAML 2.0)** via IdP do cliente (Entra ID, Okta, Google Workspace), JWT de curta duração, RBAC (Admin/Gestor/Usuário) e rotação automática de API keys de serviço. | **Sinal:** onboarding do 1º cliente externo corporativo (bloqueador de compras/InfoSec) ou demanda interna de auditoria para garantir que `user_id` não possa ser forjado no cliente. |
| **Controle de Orçamento & Concorrência** | `SUM(cost_usd)` direto em `audit_logs` + aviso apenas na resposta HTTP (`budget_warning` / header). | **Ledger mensal materializado + Redis com reserva atômica de cota** (*token bucket / pre-auth*), webhooks assíncronos (Slack/e-mail/Teams) em 80% e 100%, e suporte a teto por usuário além de equipe. | **Sinal:** concorrência simultânea de requisições ultrapassando o teto em `> 2%` (*budget overshoot*) OU reclamação de gestores que não viram o alerta 80% na resposta do usuário final. |
| **Mascaramento de PII / DLP** | Regex + validação módulo 11 para CPF e e-mail. | **Pipeline DLP em camadas** (ex.: Microsoft Presidio + regras customizáveis por tenant para CNPJ, telefone, cartão, segredos/chaves de API + modo *block* vs. *redact* + tokenização reversível opcional). | **Sinal:** clientes de setores regulados (saúde, financeiro, jurídico) exigindo cobertura de dados além de CPF/e-mail OU `> 1%` de falsos negativos detectados na amostragem de auditoria. |
| **Orquestração & Provedores de IA** | 2 provedores simulados síncronos (`orbita-fast`, `orbita-reasoning`), sem retry/fallback. | **Pool multi-provedor real** (Vertex AI/Gemini, OpenAI, Anthropic, modelos self-hosted) com *circuit breaker*, fallback automático entre regiões/provedores, *streaming* (SSE) e cache semântico para prompts repetidos. | **Sinal:** latência percebida (TTFT) `> 3s` em textos longos (exige streaming), indisponibilidade de um provedor afetando SLA (`< 99.5%`) ou `> 15%` de prompts idênticos/similares elevando custo sem ganho. |
| **Trilha de Auditoria & Compliance** | Tabela SQLite local com consulta paginada `GET /v1/audit`. | **Pipeline assíncrono append-only** (fila → storage particionado/ClickHouse ou S3 Object Lock WORM), política de retenção configurável por tenant e exportação nativa para **SIEM** (Splunk/Datadog/Sentinel). | **Sinal:** volume de auditoria `> 5M` registros/mês degradando queries operacionais OU exigência de auditoria externa (SOC 2 / ISO 27001 / LGPD) de imutabilidade WORM e retenção `>= 12 meses`. |
| **Evals & Qualidade** | 12 casos determinísticos offline rodando no CI (`evals/run_evals.py`). | **Evals contínuos por tenant/frente** combinando rubricas determinísticas + **LLM-as-a-Judge** em amostragem anonimizada de produção + *shadow testing* antes de promover novos modelos ou prompts. | **Sinal:** troca de versão de modelo externo causando queda de satisfação do usuário (`thumbs down > 10%`) ou regressão silenciosa em fluxos críticos de Office/Dev. |
| **Protótipos Office & Dev** | Office como HTML server-rendered simples; Dev como CLI *one-shot* sem execução de código. | **Office:** SPA web com histórico, conectores de documentos (RAG com ACL) e biblioteca de prompts por área. **Dev:** extensão VS Code/JetBrains + GitHub/GitLab App + sandbox efêmero (containers isolados) para agentes rodarem testes. | **Sinal:** adoção recorrente na Vértice (`> 30%` de uso semanal ativo) pedindo persistência de histórico/documentos no Office e integração nativa na IDE/PR no Dev. |

---

## 4. Princípios de Segurança Multi-Tenant (Invariantes Não Negociáveis)

Independentemente de estar em 1 ou 20 clientes, quatro invariantes guiam toda evolução da Órbita:
1. **Default-deny por tenant:** toda requisição exige identidade verificada e toda consulta/escrita carrega `tenant_id` explícito (futuramente enforçado no banco via RLS).
2. **Privacidade antes da saída:** PII e segredos são tratados **antes** de sair da borda do Gateway; payloads brutos com PII não são gravados na auditoria.
3. **Fail-closed para orçamento e segurança:** se a política de orçamento ou autenticação não puder ser verificada, o Gateway bloqueia em vez de liberar sem controle.
4. **Desacoplamento de fornecedor:** nenhum cliente (Office/Dev) fala diretamente com OpenAI/Anthropic/Google — trocar ou adicionar um modelo é mudança interna no Gateway, validada pela suíte de evals.
