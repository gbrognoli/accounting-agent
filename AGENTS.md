# AccountingAgent — Regras e Contexto do Projeto

## Contexto rápido
- Projeto integrador do curso **Engenharia de Agentes em Produção (I2A2 Brasil)** — autor: **Gabriel Brognoli**.
- Repositório público sob licença **MIT**: https://github.com/gbrognoli/accounting-agent
- Antes de propor mudanças relevantes, consulte `docs/evolucao-do-projeto.md` e a especificação do ciclo atual em `docs/`.

## Arquitetura e Convenções
- **Python + `uv`:** executar comandos sempre via `uv run ...` (`pyproject.toml` + `uv.lock`).
- **Núcleo único:** código principal em `src/accounting_agent/` (`llm/`, `agents/`, `tools/`, `skills/`, `config.py`); entregas mensais para a IA avaliadora em `desafio-1/`, `desafio-2/`, etc.
- **LLMs multi-provedor (LangChain):** tier `fast` via OpenRouter e tier `smart` via Anthropic Claude, configurados via `.env`.
- **Princípios do curso:**
  - Não usar agente quando uma função determinística resolve (validar partidas dobradas e existência das contas em código).
  - *O modelo propõe, o código valida* (critérios de parada, limite de iterações, aprovação humana e orçamento ficam no código).
  - Nunca copiar o plano de contas dentro do prompt — o agente deve consultá-lo por ferramenta.

## Segurança
- Nunca ler, imprimir ou versionar o arquivo `.env`, e nunca solicitar chaves de API no chat.

## Modo de Trabalho (Aprendizado)
- Avançar **etapa por etapa**, explicando o *porquê* técnico de cada decisão para que o autor participe e aprenda a cada ponto.
- A cada nova aula ou entrega:
  1. Rodar `uv run ruff check src tests scripts` e `uv run pytest -v`.
  2. Atualizar `docs/evolucao-do-projeto.md` com os arquivos alterados, conceitos aplicados e decisões tomadas.
  3. Manter commits frequentes e tags por versão (`v0.1`, `v0.2`, `v0.3`, `v0.4`...).
