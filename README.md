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

---

## Evolução por Versão

- **`v0.1` (Aula 01):** Estrutura oficial do projeto, roteamento híbrido de LLMs via LangChain (`OpenRouter` + `Anthropic`), testes offline e script dos 3 experimentos.
- **`v0.2` (Aula 02):** *(Próxima etapa)* `AccountingAgent 0.2` com `Estado`, `Agent Loop`, `verificar_parada`, aprovação humana, orçamento de tokens e testes dos cenários de parada.
- **`v0.3` / `v0.4` (Aulas 03–04 / Desafio 1):** Function calling formal + Planning explícito + evidências completas em `desafio-1/`.

---

## Licença

Este projeto é distribuído sob a licença **MIT** — consulte o arquivo [LICENSE](LICENSE).
