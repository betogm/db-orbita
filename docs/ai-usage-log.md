# Registro de Uso de IA — Plataforma Órbita

Este documento registra como ferramentas de IA foram utilizadas durante o desenvolvimento da Plataforma Órbita, seguindo disciplina de **Spec-Driven Development (SDD)** com OpenSpec, incluindo **decisões humanas e correções feitas nas saídas da IA**.

## Premissas de uso
- Toda feature começa com especificação revisada pelo Tech Lead (`openspec/changes/`) antes de gerar código.
- Nenhum código gerado é aceito sem revisão e testes automatizados (`pytest`).
- O registro é atualizado continuamente a cada ciclo de trabalho.

---

## Diário de Sessões

### Dia 1 — Setup, SDD e Especificação Inicial (`01-gateway-core`)
- **Ferramenta / Assistente:** Antigravity CLI
- **O que foi feito com apoio de IA:**
  - Definição da estrutura do repositório mapeando os 7 entregáveis.
  - Configuração do OpenSpec (`openspec/config.yaml`) com invariantes arquiteturais.
  - Redação inicial da change `01-gateway-core` (`proposal.md`, specs de `tenant-isolation` e `model-routing`, `design.md` e `tasks.md`).
- **Decisões humanas / Ajustes feitos:**
  - Definição da stack enxuta (Python/FastAPI + SQLite + pytest + Typer/Rich) para eliminar fricção de setup na avaliação.
  - Compressão do cronograma de desenvolvimento para 4 dias, reservando 3 dias para revisão, evals, documentação fina e ensaio da apresentação de 20 minutos.
- **Erros / Correções necessárias:**
  - Na primeira geração de `src/gateway/auth.py` e `src/gateway/main.py`, a IA usou `Depends(...)` como valor padrão de parâmetro (padrão antigo do FastAPI), disparando 5 alertas `B008` no `ruff`. Corrigido para `Annotated[..., Depends(...)]` e `Annotated[..., Header(...)]`.
  - Adicionado `asyncio_default_fixture_loop_scope = "function"` no `pyproject.toml` para eliminar warning de depreciação do `pytest-asyncio`.
