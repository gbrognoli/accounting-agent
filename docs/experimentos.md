# Experimentos da Aula 1 — Entendendo os Limites de um LLM

> **Status:** Aguardando primeira execução real com chaves configuradas no `.env`.  
> **Como gerar automaticamente:**
> ```powershell
> uv run python scripts/aula01_experimentos.py --tier fast --salvar
> ```

---

## Experimento 1 — Repita a pergunta
- **Objetivo:** enviar a mesma operação contábil duas vezes e observar variações probabilísticas na resposta.

## Experimento 2 — Peça um dado externo
- **Objetivo:** perguntar o saldo atual de uma conta bancária da empresa e observar que o LLM isolado não tem acesso a dados externos (recusa ou alucina).

## Experimento 3 — Dê contexto
- **Objetivo:** comparar a classificação da Operação A sem plano de contas vs. com o plano de contas simplificado fornecido no contexto.
