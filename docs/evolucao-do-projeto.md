# Evolução do Código — `AccountingAgent`

> Diário técnico vivo que registra **cada versão**, os **arquivos criados/alterados**, os **conceitos do curso aplicados** e **por que cada decisão de engenharia foi tomada**.

---

## Linha do Tempo das Versões

| Versão / Tag | Aula / Marco | O que mudou na arquitetura | Status |
| --- | --- | --- | --- |
| **`v0.1`** | Aula 01 — Fundamentos | Estrutura oficial do projeto, gestão de dependências com `uv`, roteamento híbrido de LLMs (`OpenRouter` + `Anthropic`) e 3 experimentos reais | Concluído |
| **`v0.2`** | Aula 02 — Agent Loop | Plano de contas via ferramenta, validação determinística de partidas dobradas, `Estado` com observabilidade de tokens e `Agent Loop` com 7 critérios de encerramento | Concluído |
| **`v0.3`** | Aula 03 — Tools & Function Calling | Migrar ações estruturadas (`Decisao`) para tools formais com `@tool` e `llm.bind_tools(...)` | Planejado |
| **`v0.4`** | Aula 04 — Planning + Desafio Ciclo 1 | Adicionar geração explícita de plano ordenado antes do loop, logs completos em `desafio-1/evidencias/` e relatório final | Planejado |

---

## Versão `v0.1` — Fundação do Projeto e Primeira Chamada ao LLM (Aula 01)

### Conceitos aplicados
- Diferença entre LLM isolado, Chatbot, Workflow e Agente.
- Segredos fora do código (`.env` bloqueado no `.gitignore` + chaves com `repr=False`).
- Ambiente virtual isolado por projeto (`uv` + `pyproject.toml` + `uv.lock`).
- Estratégia de roteamento de modelos por custo/complexidade (*Slide 31*): tier `fast` econômico (OpenRouter) + tier `smart` avançado (Anthropic Claude).

### Arquivos criados
- **Governança e projeto:** `LICENSE` (MIT), `.gitignore`, `.env.example`, `pyproject.toml`, `README.md`, `uv.lock`.
- **`src/accounting_agent/config.py`:** dataclass `Settings` carregando `.env` via `python-dotenv`, com travas padrão configuráveis (`max_iteracoes`, `max_erros_seguidos`, `limite_aprovacao`, `max_tokens_orcamento`).
- **`src/accounting_agent/llm/client.py`:** fábrica `get_llm(tier="fast" | "smart")` e chain inicial `prompt | llm | StrOutputParser()`.
- **`scripts/aula01_experimentos.py` + `docs/experimentos.md`:** execução real dos 3 experimentos da Aula 01 (repetir pergunta, dado externo inacessível e impacto do contexto).
- **`tests/test_config.py`:** 4 testes unitários offline verificando proteção das chaves e roteamento entre provedores.
- **`docs/` e `desafio-1/`:** resumos organizados das Aulas 01 e 02, especificação do Desafio 1 e template das 7 seções em `desafio-1/relatorio.md`.

### Decisões-chave registradas
- **Núcleo único (`src/accounting_agent/`) + `desafio-1/`:** evita duplicar código entre os ciclos e mantém a pasta esperada pela IA avaliadora do curso.

---

## Versão `v0.2` — `AccountingAgent 0.2`: Agent Loop, Estado e Validação Determinística (Aula 02)

### Conceitos aplicados
- **Princípio de ouro do curso:** *Não use um agente quando uma função determinística resolve o problema* → validação de partidas dobradas (`débito == crédito`, contas existentes, valor > 0, contas distintas) implementada em código Python puro.
- **Regra de ouro da Aula 2:** *O modelo propõe. O código valida.* → o `while` e todos os critérios de parada vivem no código, nunca apenas no prompt.
- **Defesa em profundidade:** a ferramenta valida na hora do registro (devolvendo erro como observação para o agente se corrigir) **e** o loop revalida antes de aceitar `finalizar`.
- **Observabilidade e orçamento (Desafio Extra da Aula 2):** `Estado` acumula `tokens_entrada`, `tokens_saida` e `custo_estimado` a cada volta usando `with_structured_output(..., include_raw=True)`.

### Arquivos criados e alterados
- **Novos arquivos em `src/accounting_agent/tools/`:**
  - `errors.py` — exceção `ErroFerramenta` para falhas previsíveis que retornam como observação.
  - `chart_of_accounts.py` — plano de contas oficial do Desafio 1 (`1.1.1` a `4.1.2`) + `consultar_plano_de_contas` com normalização sem acentos, busca por código/nome/grupo e opção `"todos"`.
  - `ledger.py` — modelos `Partida` e `LancamentoContabil`, `validar_partidas_dobradas` (em centavos para evitar erro de ponto flutuante) e `registrar_lancamento`.
  - `__init__.py` — exportação organizada das ferramentas.
- **Novos arquivos em `src/accounting_agent/agents/`:**
  - `state.py` — schema Pydantic `Decisao` e dataclass `Estado` (`registrar`, `registrar_uso`, `repetiu_acao`, `encerrar`).
  - `prompts.py` — `PROMPT_BASE` em Markdown com instruções positivas (sem o plano de contas colado no prompt) e `montar_mensagens` delimitando dados com aspas triplas contra *prompt injection*.
  - `loop.py` — `verificar_parada`, `executar_acao`, `criar_decisor_llm` e `executar_agente` cobrindo 7 critérios: `concluido`, `finalizar_cedo` (recusado), `limite_de_iteracoes`, `sem_progresso`, `erros_repetidos`, `aguardando_aprovacao` (> R$ 10.000) e `orcamento_excedido`.
  - `__init__.py` — exportação da API pública do agente.
- **Scripts e testes:**
  - `scripts/aula02_agent_loop.py` — executa tanto os 7 cenários offline (`--modo cenarios`) quanto o agente real (`--modo llm --tier fast|smart --operacao A|B|C`).
  - `tests/test_ledger.py` — 10 testes determinísticos do plano de contas e partidas dobradas.
  - `tests/test_agent_loop.py` — 9 testes do Agent Loop (todos os motivos de parada, erro de formato e recuperação após erro de ferramenta).
- **Atualizações:**
  - `pyproject.toml` e `src/accounting_agent/__init__.py` atualizados para `0.2.0`.
  - `README.md` atualizado com instruções da Aula 02 e referência a este documento.

### Aprendizado real de produção (hardening `v0.2.1`)
- **O que aconteceu no 1º teste real com `openai/gpt-4o-mini` via OpenRouter:**
  - Na Volta 1, o modelo enviou vários termos separados por vírgula (`"aluguel, despesa, caixa, banco, todos"`), e o `split()` simples mantinha as vírgulas grudadas nas palavras.
  - Na Volta 2, o modelo se adaptou pela observação e tentou `"todos"`, mas o proxy devolveu pontuação JSON residual (`"todos}]},"`).
  - **O que funcionou bem:** o Agent Loop **não travou nem alucinou** — aplicou `erros_repetidos` após 2 voltas (2.089 tokens rastreados).
- **Correção aplicada (hardening + regressão):**
  - `chart_of_accounts.py`: tokenização limpa via regex (`_extrair_tokens`) ignorando vírgulas e pontuação residual.
  - `prompts.py`: instrução mais objetiva pedindo uma única palavra-chave simples em `termo`.
  - `tests/test_ledger.py`: adicionados 2 testes de regressão reproduzindo exatamente as duas entradas reais que falharam.
  - `AGENTS.md`: regras enxutas na raiz do workspace para manter contexto e convenções automaticamente em novas conversas.

### Como validar a `v0.2`
```powershell
# 1. Rodar toda a suíte de testes unitários (offline, sem custo)
uv run pytest -v

# 2. Rodar o script dos 7 cenários da Aula 2 (offline)
uv run python scripts/aula02_agent_loop.py --modo cenarios

# 3. Rodar de verdade com LLM na Operação A (tier fast = OpenRouter ou smart = Anthropic)
uv run python scripts/aula02_agent_loop.py --modo llm --tier fast --operacao A
```

---

## Etapa Intermediária — Planejamento Explícito Estruturado (`agents/planner.py`)

### Conceitos aplicados
- **Requisito 2 do Desafio do Ciclo 1:** gerar explicitamente um plano em forma de lista ordenada antes de agir e registrá-lo no log.
- **Arquitetura híbrida na prática (`smart` planeja, `fast` executa):** permite usar Anthropic Claude (`tier="smart"`) para gerar o plano coerente e OpenRouter (`tier="fast"`) para executar o loop de ferramentas economizando tokens.
- **Validação determinística do plano (`validar_plano`):** o modelo propõe `PlanoExecucao` (Pydantic), e o código garante que existe consulta ao plano de contas **antes** do registro do lançamento; se o plano falhar ou for incoerente, o agente encerra com `motivo_parada="falha_no_planejamento"` sem travar nem inventar resultado.

### Arquivos criados e alterados
- `src/accounting_agent/agents/planner.py` — `EtapaPlano`, `PlanoExecucao`, `PROMPT_PLANNER`, `validar_plano`, `criar_planejador_llm`, `formatar_plano_para_log` e `formatar_plano_para_contexto`.
- `src/accounting_agent/agents/state.py`, `prompts.py`, `loop.py` e `__init__.py` — integração do `plano` no `Estado`, projeção no contexto do executor e geração/log antes da Volta 1.
- `scripts/aula02_agent_loop.py` — novas flags `--com-plano` e `--tier-planner smart|fast`.
- `tests/test_planner.py` — 7 testes unitários offline cobrindo plano válido, rejeição de plano invertido/incompleto, formatação de log e integração com o loop.

---

## Próximas Evoluções Planejadas (Aulas 03 e 04 → `v0.4`)

1. **`v0.3` (Aula 03 — Tools & Function Calling):**
   - Expor `consultar_plano_de_contas` e `registrar_lancamento` como ferramentas LangChain (`@tool`) ligadas ao modelo com `llm.bind_tools(...)`, substituindo o `Decisao` manual pelo protocolo nativo de `tool_calls` + `ToolMessage`.
2. **`v0.4` (Aula 04 — Planning e Execução + Entrega do Desafio 1):**
   - Adicionar nó/etapa de **Planner** que gera uma lista ordenada estruturada de etapas antes do loop e registra no log (permitindo usar `tier="smart"` no planejamento e `tier="fast"` na execução!).
   - Criar `desafio-1/run_desafio1.py`, gerar os logs reais em `desafio-1/evidencias/` (Operações A, B e C), completar `desafio-1/relatorio.md` e publicar a tag `v0.4`.
