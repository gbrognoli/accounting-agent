"""Script executável da Aula 2 — AccountingAgent 0.2 (Agent Loop).

Exemplos de uso:
    # 1. Rodar os 7 cenários roteirizados offline (sem gastar API)
    uv run python scripts/aula02_agent_loop.py --modo cenarios

    # 2. Rodar de verdade com LLM na Operação A (obrigatória do Desafio 1)
    uv run python scripts/aula02_agent_loop.py --modo llm --tier fast --operacao A

    # 3. Rodar com Claude (Anthropic) na Operação B ou em texto livre
    uv run python scripts/aula02_agent_loop.py --modo llm --tier smart --operacao B
"""

from __future__ import annotations

import argparse

from accounting_agent.agents import (
    Decisao,
    Estado,
    criar_decisor_llm,
    criar_planejador_llm,
    executar_agente,
)
from accounting_agent.config import load_settings
from accounting_agent.llm import get_llm

OPERACOES_DESAFIO_1: dict[str, str] = {
    "A": (
        "Pagamento do aluguel do escritório referente a novembro de 2026, "
        "no valor de R$ 2.500,00, por transferência bancária."
    ),
    "B": "Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro.",
    "C": (
        "Recebimento de R$ 1.200,00 de um cliente, referente a uma duplicata, "
        "depositado na conta bancária."
    ),
}


def _d(acao: str, **kwargs: object) -> Decisao:
    return Decisao(pensamento="(decisão roteirizada)", acao=acao, **kwargs)  # type: ignore[arg-type]


def _roteiro(decisoes: list[Decisao]):
    fila = list(decisoes)

    def decisor(estado: Estado) -> Decisao:
        return fila.pop(0) if len(fila) > 1 else fila[0]

    return decisor


def rodar_cenarios_offline() -> None:
    """Executa os 7 cenários de parada da Aula 2 sem chamar a API."""
    lancar_aluguel = {
        "debito": "4.1.2",
        "credito": "1.1.2",
        "valor": 2500.0,
        "historico": "Pagamento de aluguel do escritório — nov/2026",
        "justificativa": "Reconhecimento de despesa com aluguel paga via banco.",
    }

    cenarios: dict[str, tuple[list[Decisao], str]] = {
        "sucesso": (
            [
                _d("consultar_plano_de_contas", termo="aluguel"),
                _d("consultar_plano_de_contas", termo="bancos"),
                _d("registrar_lancamento", **lancar_aluguel),
                _d("finalizar", resposta_final="Lançamento do aluguel concluído."),
            ],
            "concluido",
        ),
        "finalizar_cedo": (
            [
                _d("finalizar", resposta_final="Pronto."),
                _d("consultar_plano_de_contas", termo="aluguel"),
                _d("consultar_plano_de_contas", termo="bancos"),
                _d("registrar_lancamento", **lancar_aluguel),
                _d("finalizar", resposta_final="Agora sim, lançado."),
            ],
            "concluido",
        ),
        "limite_de_iteracoes": (
            [
                _d("consultar_plano_de_contas", termo=t)
                for t in ["aluguel", "bancos", "caixa", "clientes", "fornecedores", "receita"]
            ],
            "limite_de_iteracoes",
        ),
        "sem_progresso": (
            [_d("consultar_plano_de_contas", termo="aluguel")],
            "sem_progresso",
        ),
        "erros_repetidos": (
            [
                _d(
                    "registrar_lancamento",
                    debito="9.9.9",
                    credito="1.1.2",
                    valor=100.0,
                    historico="Teste 1",
                ),
                _d(
                    "registrar_lancamento",
                    debito="8.8.8",
                    credito="1.1.2",
                    valor=100.0,
                    historico="Teste 2",
                ),
            ],
            "erros_repetidos",
        ),
        "aguardando_aprovacao": (
            [
                _d("consultar_plano_de_contas", termo="aluguel"),
                _d(
                    "registrar_lancamento",
                    debito="4.1.2",
                    credito="1.1.2",
                    valor=25_000.0,
                    historico="Aluguel anual antecipado",
                ),
            ],
            "aguardando_aprovacao",
        ),
    }

    print("=== Aula 2 — Cenários Offline de Critérios de Encerramento ===\n")
    ok = 0
    for nome, (decisoes, esperado) in cenarios.items():
        estado = executar_agente(
            OPERACOES_DESAFIO_1["A"],
            _roteiro(decisoes),
            verbose=False,
        )
        passou = estado.motivo_parada == esperado
        simbolo = "[OK]" if passou else "[FALHA]"
        print(f"{simbolo} {nome:22s} -> {estado.motivo_parada} ({estado.iteracao} volta(s))")
        if passou:
            ok += 1

    # 7º cenário (Desafio Extra): orçamento de tokens/custo excedido
    def decisor_caro(estado: Estado) -> Decisao:
        estado.registrar_uso(tokens_entrada=15_000, tokens_saida=6_000, custo=0.05)
        return _d("consultar_plano_de_contas", termo="aluguel")

    estado_orcamento = executar_agente(
        OPERACOES_DESAFIO_1["A"],
        decisor_caro,
        max_tokens=20_000,
        verbose=False,
    )
    passou_orc = estado_orcamento.motivo_parada == "orcamento_excedido"
    print(
        f"{'[OK]' if passou_orc else '[FALHA]'} {'orcamento_excedido':22s} -> "
        f"{estado_orcamento.motivo_parada} ({estado_orcamento.tokens_totais} tokens)"
    )
    if passou_orc:
        ok += 1

    print(f"\nResultado: {ok}/{len(cenarios) + 1} cenários corretos.")


def rodar_com_llm(
    tier: str,
    operacao: str,
    com_plano: bool = False,
    tier_planner: str | None = None,
) -> None:
    """Executa o AccountingAgent com LLM real (opcionalmente com Planner antes do loop)."""
    cfg = load_settings()
    texto_operacao = OPERACOES_DESAFIO_1.get(operacao.upper(), operacao)
    modelo = cfg.openrouter_model if tier == "fast" else cfg.anthropic_model

    planejador = None
    if com_plano:
        t_plan = tier_planner or "smart"
        modelo_plan = cfg.openrouter_model if t_plan == "fast" else cfg.anthropic_model
        print(f"=== AccountingAgent — Planner ({t_plan}: {modelo_plan}) + Executor ({tier}: {modelo}) ===")
        llm_planner = get_llm(tier=t_plan, settings=cfg)  # type: ignore[arg-type]
        planejador = criar_planejador_llm(llm_planner)
    else:
        print(f"=== AccountingAgent 0.2 — Execução Real (tier={tier}, modelo={modelo}) ===")

    print(f"Operação: {texto_operacao}\n")

    llm = get_llm(tier=tier, settings=cfg)  # type: ignore[arg-type]
    decisor = criar_decisor_llm(llm)
    executar_agente(
        texto_operacao,
        decisor,
        planejador=planejador,
        max_iteracoes=cfg.max_iteracoes,
        max_erros=cfg.max_erros_seguidos,
        limite_aprovacao=cfg.limite_aprovacao,
        max_tokens=cfg.max_tokens_orcamento,
        verbose=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa o AccountingAgent 0.2 (Aula 2).")
    parser.add_argument(
        "--modo",
        choices=["cenarios", "llm"],
        default="cenarios",
        help="'cenarios' testa os 7 critérios offline; 'llm' executa contra um LLM real.",
    )
    parser.add_argument(
        "--tier",
        choices=["fast", "smart"],
        default="fast",
        help="Tier do LLM executor no .env (usado quando --modo llm).",
    )
    parser.add_argument(
        "--operacao",
        default="A",
        help="Letra A, B, C do Desafio 1 ou texto livre da operação contábil.",
    )
    parser.add_argument(
        "--com-plano",
        action="store_true",
        help="Ativa a etapa de planejamento explícito estruturado antes do Agent Loop.",
    )
    parser.add_argument(
        "--tier-planner",
        choices=["fast", "smart"],
        default="smart",
        help="Tier do LLM usado para gerar o plano quando --com-plano está ativo (padrão: smart).",
    )
    args = parser.parse_args()

    if args.modo == "cenarios":
        rodar_cenarios_offline()
    else:
        rodar_com_llm(
            tier=args.tier,
            operacao=args.operacao,
            com_plano=args.com_plano,
            tier_planner=args.tier_planner,
        )


if __name__ == "__main__":
    main()
