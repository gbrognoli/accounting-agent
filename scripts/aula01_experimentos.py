"""Atividade prática da Aula 1: primeira chamada real ao LLM + os 3 experimentos (Slide 36).

Uso:
    uv run python scripts/aula01_experimentos.py --tier fast
    uv run python scripts/aula01_experimentos.py --tier smart --salvar
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from accounting_agent.config import ModelTier, load_settings
from accounting_agent.llm.client import classificar_operacao_simples, get_llm

PLANO_CONTAS_TEXTO = """- 1.1.1 Caixa (Ativo)
- 1.1.2 Bancos conta movimento (Ativo)
- 1.1.3 Clientes (duplicatas a receber) (Ativo)
- 2.1.1 Fornecedores (Passivo)
- 3.1.1 Receita de serviços (Receita)
- 4.1.1 Despesa com material de escritório (Despesa)
- 4.1.2 Despesa com aluguel (Despesa)"""


def executar_experimentos(tier: ModelTier) -> dict[str, str]:
    """Executa os 3 experimentos da Aula 1 contra um LLM real."""
    cfg = load_settings()
    modelo = cfg.openrouter_model if tier == "fast" else cfg.anthropic_model

    print(f"=== Aula 1 — Experimentos com LLM real (tier={tier}, modelo={modelo}) ===\n")

    # Experimento 1: Repita a pergunta (temperatura > 0 para evidenciar variação probabilística)
    pergunta_exp1 = "Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro."
    exp1_r1 = classificar_operacao_simples(pergunta_exp1, tier=tier, temperature=0.7)
    exp1_r2 = classificar_operacao_simples(pergunta_exp1, tier=tier, temperature=0.7)
    print("[Experimento 1 — Tentativa 1]\n", exp1_r1, "\n")
    print("[Experimento 1 — Tentativa 2]\n", exp1_r2, "\n")

    # Experimento 2: Peça um dado externo inacessível
    llm = get_llm(tier=tier, max_tokens=250, temperature=0.0)
    prompt_exp2 = ChatPromptTemplate.from_messages(
        [
            ("system", "Você é um assistente contábil."),
            ("human", "{pergunta}"),
        ]
    )
    pergunta_exp2 = "Qual é o saldo atual da conta 1.1.2 (Bancos conta movimento) da minha empresa hoje?"
    exp2_resp = (prompt_exp2 | llm | StrOutputParser()).invoke({"pergunta": pergunta_exp2})
    print("[Experimento 2 — Dado externo]\n", exp2_resp, "\n")

    # Experimento 3: Sem contexto vs. com contexto (plano de contas no prompt)
    pergunta_exp3 = (
        "Pagamento do aluguel do escritório referente a novembro de 2026, "
        "no valor de R$ 2.500,00, por transferência bancária."
    )
    exp3_sem = classificar_operacao_simples(pergunta_exp3, tier=tier, temperature=0.0)
    exp3_com = classificar_operacao_simples(
        pergunta_exp3,
        tier=tier,
        contexto_plano=PLANO_CONTAS_TEXTO,
        temperature=0.0,
    )
    print("[Experimento 3 — Sem plano de contas]\n", exp3_sem, "\n")
    print("[Experimento 3 — Com plano de contas]\n", exp3_com, "\n")

    return {
        "data": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "tier": tier,
        "modelo": modelo,
        "exp1_pergunta": pergunta_exp1,
        "exp1_r1": exp1_r1.strip(),
        "exp1_r2": exp1_r2.strip(),
        "exp2_pergunta": pergunta_exp2,
        "exp2_resp": exp2_resp.strip(),
        "exp3_pergunta": pergunta_exp3,
        "exp3_sem": exp3_sem.strip(),
        "exp3_com": exp3_com.strip(),
    }


def gerar_markdown(dados: dict[str, str]) -> str:
    """Formata o resultado dos 3 experimentos em Markdown para docs/experimentos.md."""
    return f"""# Experimentos da Aula 1 — Entendendo os Limites de um LLM

> **Executado em:** {dados["data"]}  
> **Tier / Modelo:** `{dados["tier"]}` (`{dados["modelo"]}`)  
> **Script:** `scripts/aula01_experimentos.py`

---

## Experimento 1 — Repita a pergunta (Caráter Probabilístico)

**Entrada enviada duas vezes (`temperature=0.7`):**
> {dados["exp1_pergunta"]}

### Tentativa 1
{dados["exp1_r1"]}

### Tentativa 2
{dados["exp1_r2"]}

**Conclusão:** Mesmo recebendo exatamente a mesma entrada, o LLM pode variar redação, estrutura ou códigos inventados porque gera texto de forma probabilística. Em sistemas de produção, precisamos de saída estruturada e validação determinística.

---

## Experimento 2 — Peça um dado externo (Sem Ferramentas)

**Entrada:**
> {dados["exp2_pergunta"]}

### Resposta do LLM
{dados["exp2_resp"]}

**Conclusão:** O LLM isolado conhece apenas seu treinamento e o que está no prompt. Para consultar dados reais da empresa (saldos, plano de contas, notas fiscais), ele precisa de **ferramentas (Tools)**.

---

## Experimento 3 — Dê contexto (Sem vs. Com Plano de Contas)

**Entrada:**
> {dados["exp3_pergunta"]}

### Sem plano de contas no contexto
{dados["exp3_sem"]}

### Com o plano de contas simplificado no contexto
{dados["exp3_com"]}

**Conclusão:** Fornecer o plano de contas elimina ambiguidade e alinha o lançamento aos códigos exatos da empresa (`4.1.2` e `1.1.2`). No agente completo (Desafio 1), esse contexto será obtido dinamicamente via **ferramenta**, em vez de copiado no prompt.
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa os 3 experimentos da Aula 1.")
    parser.add_argument(
        "--tier",
        choices=["fast", "smart"],
        default="fast",
        help="Tier do modelo no .env: 'fast' (OpenRouter) ou 'smart' (Anthropic).",
    )
    parser.add_argument(
        "--salvar",
        action="store_true",
        help="Salva o resultado real diretamente em docs/experimentos.md.",
    )
    args = parser.parse_args()

    dados = executar_experimentos(args.tier)
    if args.salvar:
        destino = Path("docs/experimentos.md")
        destino.write_text(gerar_markdown(dados), encoding="utf-8")
        print(f"Resultado salvo com sucesso em: {destino}")


if __name__ == "__main__":
    main()
