# AccountingAgent (`MeuAssistenteContábil`)

Projeto prático desenvolvido no curso **Engenharia de Agentes em Produção** (I2A2 Brasil — Série IA para Experts).

> **Princípio orientador:** *Não use um agente quando uma função determinística resolve o problema.*  
> **Regra de ouro do Agent Loop:** *O modelo propõe. O código valida.*

---

## Estrutura do Repositório

```text
accounting-agent/
├── pyproject.toml                  # Dependências e metadados gerenciados com uv
├── README.md                       # Instruções de instalação e execução
├── LICENSE                         # Licença MIT
├── .env.example                    # Modelo de variáveis de ambiente (sem chaves reais)
├── .gitignore                      # Protege .env e artefatos locais
├── src/
│   └── accounting_agent/
│       ├── config.py               # Leitura segura do .env e limites do agente
│       ├── llm/                    # Roteamento híbrido (OpenRouter 'fast' + Anthropic 'smart')
│       ├── agents/                 # Estado, prompts e Agent Loop
│       ├── tools/                  # Ferramentas contábeis e validação determinística
│       └── skills/                 # Reservado para o Ciclo 2
├── scripts/                        # Scripts executáveis por aula
├── tests/                          # Testes automatizados (pytest, offline)
├── docs/                           # Notas das aulas, especificação e experimentos
└── desafio-1/                      # Entrega estruturada do Desafio do Ciclo 1 (relatório e evidências)
```

---

## Pré-requisitos e Instalação (`uv`)

1. Instale o [uv](https://docs.astral.sh/uv/) (gerenciador moderno de Python e ambientes virtuais).
2. Crie o ambiente virtual e instale as dependências do projeto:

```powershell
uv sync
```

3. Crie o arquivo `.env` a partir do `.env.example` e preencha **localmente** suas chaves de API (nunca envie o `.env` para o Git):

```powershell
Copy-Item .env.example .env
```

Variáveis principais:
- `OPENROUTER_API_KEY` + `OPENROUTER_MODEL` — tier `fast` (modelo econômico/rápido)
- `ANTHROPIC_API_KEY` + `ANTHROPIC_MODEL` — tier `smart` (Claude para raciocínio complexo)

---

## Como Executar

### Testes unitários (offline, sem custo de API)
```powershell
uv run pytest
```

### Aula 01 — Primeira chamada real ao LLM e 3 experimentos
```powershell
# Usando o tier econômico (OpenRouter) e salvando em docs/experimentos.md
uv run python scripts/aula01_experimentos.py --tier fast --salvar

# Ou usando o tier avançado (Anthropic Claude)
uv run python scripts/aula01_experimentos.py --tier smart
```

### Aula 02 — `AccountingAgent 0.2` (Agent Loop estruturado)
```powershell
# 1. Testar todos os 7 critérios de parada offline (sem custo de API)
uv run python scripts/aula02_agent_loop.py --modo cenarios

# 2. Executar o agente de verdade na Operação A (ou B, C ou texto livre)
uv run python scripts/aula02_agent_loop.py --modo llm --tier fast --operacao A
uv run python scripts/aula02_agent_loop.py --modo llm --tier smart --operacao A
```

### Aula 03 — `AccountingAgent 0.3` (Function Calling nativo + Planejamento Explícito)
```powershell
# 1. Testar os cenários de Function Calling offline (sem custo de API)
uv run python scripts/aula03_function_calling.py --modo cenarios

# 2. Executar com Function Calling real + Planner (Claude planeja, OpenRouter executa)
uv run python scripts/aula03_function_calling.py --modo llm --com-plano --tier-planner smart --tier fast --operacao A
```

---

## Evolução por Versão

Acompanhe o histórico detalhado de cada mudança e decisão arquitetural em [docs/evolucao-do-projeto.md](docs/evolucao-do-projeto.md).

- **`v0.1` (Aula 01):** Estrutura oficial do projeto, roteamento híbrido de LLMs via LangChain (`OpenRouter` + `Anthropic`), testes offline e 3 experimentos reais.
- **`v0.2` (Aula 02):** `AccountingAgent 0.2` com plano de contas por ferramenta, validação determinística de partidas dobradas, `Estado` com observabilidade de tokens/orçamento, `Agent Loop` com 7 critérios de parada e suíte completa de testes offline.
- **`v0.3` (Aula 03):** `AccountingAgent 0.3` com **Function Calling formal** (`StructuredTool` + `llm.bind_tools` + `ToolMessage`), isolamento de estado por execução, **Planejamento Explícito** com status vivo das etapas e compatibilidade multi-provedor (OpenRouter e Anthropic).
- **`v0.4` (Aula 04 / Desafio 1):** Empacotamento final em `desafio-1/` (`run_desafio1.py`, evidências reais das Operações A/B/C e relatório completo de 7 seções).

---

## Licença

Este projeto é distribuído sob a licença **MIT** — consulte o arquivo [LICENSE](LICENSE).
