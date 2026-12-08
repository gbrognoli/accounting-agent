"""Script executável da Aula 3 — AccountingAgent 0.3 (Function Calling nativo + Planner).

Exemplos de uso:
    # 1. Rodar cenários offline de Function Calling (sem gastar API)
    uv run python scripts/aula03_function_calling.py --modo cenarios

    # 2. Rodar de verdade com Function Calling na Operação A (OpenRouter fast)
    uv run python scripts/aula03_function_calling.py --modo llm --tier fast --operacao A

    # 3. Rodar workflow completo (Planner Claude + Executor Function Calling OpenRouter)
    uv run python scripts/aula03_function_calling.py --modo llm --com-plano --tier-planner smart --tier fast --operacao A
"""

from __future__ import annotations

import argparse

from langchain_core.messages import AIMessage, BaseMessage

from accounting_agent.agents import (
    criar_planejador_llm,
    executar_agente_com_tools,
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


def _tc(nome: str, args: dict[str, object], call_id: str) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": nome, "args": args, "id": call_id}])


def _roteiro_mensagens(respostas: list[AIMessage]):
    fila = list(respostas)

    def invocador(mensagens: list[BaseMessage]) -> AIMessage:
        return fila.pop(0) if len(fila) > 1 else fila[0]

    return invocador


def rodar_cenarios_offline() -> None:
    """Valida todos os cenários de Function Calling nativo offline."""
    args_aluguel = {
        "debito": "4.1.2",
        "credito": "1.1.2",
        "valor": 2500.0,
        "historico": "Pagamento do aluguel do escritório — nov/2026",
        "justificativa": "Débito em Despesa com aluguel e crédito em Bancos conta movimento.",
    }

    cenarios: dict[str, tuple[list[AIMessage], str]] = {
        "sucesso_function_calling": (
            [
                _tc("consultar_plano_de_contas", {"termo": "aluguel"}, "c1"),
                _tc("consultar_plano_de_contas", {"termo": "bancos"}, "c2"),
                _tc("registrar_lancamento", args_aluguel, "c3"),
                AIMessage(content="Lançamento concluído com sucesso."),
            ],
            "concluido",
        ),
        "finalizar_cedo_recusado": (
            [
                AIMessage(content="Pronto, terminei!"),
                _tc("consultar_plano_de_contas", {"termo": "todos"}, "c1"),
                _tc("registrar_lancamento", args_aluguel, "c2"),
                AIMessage(content="Agora sim, registrado e validado."),
            ],
            "concluido",
        ),
        "limite_de_iteracoes": (
            [
                _tc("consultar_plano_de_contas", {"termo": t}, f"c{i}")
                for i, t in enumerate(["aluguel", "bancos", "caixa", "clientes", "receita", "material"])
            ],
            "limite_de_iteracoes",
        ),
        "sem_progresso": (
            [_tc("consultar_plano_de_contas", {"termo": "aluguel"}, "c1")],
            "sem_progresso",
        ),
        "erros_repetidos": (
            [
                _tc("registrar_lancamento", {**args_aluguel, "debito": "9.9.9"}, "c1"),
                _tc("registrar_lancamento", {**args_aluguel, "debito": "8.8.8"}, "c2"),
            ],
            "erros_repetidos",
        ),
        "aguardando_aprovacao": (
            [
                _tc("consultar_plano_de_contas", {"termo": "todos"}, "c1"),
                _tc("registrar_lancamento", {**args_aluguel, "valor": 25_000.0}, "c2"),
            ],
            "aguardando_aprovacao",
        ),
    }

    print("=== Aula 3 — Cenários Offline de Function Calling (@tool + bind_tools) ===\n")
    ok = 0
    for nome, (respostas, esperado) in cenarios.items():
        estado = executar_agente_com_tools(
            OPERACOES_DESAFIO_1["A"],
            invocador=_roteiro_mensagens(respostas),
            verbose=False,
        )
        passou = estado.motivo_parada == esperado
        print(
            f"{'[OK]' if passou else '[FALHA]'} {nome:26s} -> "
            f"{estado.motivo_parada} ({estado.iteracao} volta(s))"
        )
        if passou:
            ok += 1

    print(f"\nResultado: {ok}/{len(cenarios)} cenários corretos.")


def rodar_com_llm(
    tier: str,
    operacao: str,
    com_plano: bool = False,
    tier_planner: str = "smart",
) -> None:
    """Executa o AccountingAgent 0.3 com Function Calling real contra OpenRouter/Anthropic."""
    cfg = load_settings()
    texto_operacao = OPERACOES_DESAFIO_1.get(operacao.upper(), operacao)
    modelo = cfg.openrouter_model if tier == "fast" else cfg.anthropic_model

    planejador = None
    if com_plano:
        modelo_plan = cfg.openrouter_model if tier_planner == "fast" else cfg.anthropic_model
        print(
            f"=== AccountingAgent 0.3 (Function Calling) — "
            f"Planner ({tier_planner}: {modelo_plan}) + Executor ({tier}: {modelo}) ==="
        )
        llm_planner = get_llm(tier=tier_planner, settings=cfg)  # type: ignore[arg-type]
        planejador = criar_planejador_llm(llm_planner)
    else:
        print(f"=== AccountingAgent 0.3 (Function Calling) — tier={tier}, modelo={modelo} ===")

    print(f"Operação: {texto_operacao}\n")

    llm = get_llm(tier=tier, settings=cfg)  # type: ignore[arg-type]
    executar_agente_com_tools(
        texto_operacao,
        llm=llm,
        planejador=planejador,
        max_iteracoes=cfg.max_iteracoes,
        max_erros=cfg.max_erros_seguidos,
        limite_aprovacao=cfg.limite_aprovacao,
        max_tokens=cfg.max_tokens_orcamento,
        verbose=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa o AccountingAgent 0.3 (Function Calling).")
    parser.add_argument(
        "--modo",
        choices=["cenarios", "llm"],
        default="cenarios",
        help="'cenarios' roda offline; 'llm' executa com Function Calling real.",
    )
    parser.add_argument(
        "--tier",
        choices=["fast", "smart"],
        default="fast",
        help="Tier do LLM executor (OpenRouter 'fast' ou Anthropic 'smart').",
    )
    parser.add_argument(
        "--operacao",
        default="A",
        help="Operação A, B, C do Desafio 1 ou texto livre.",
    )
    parser.add_argument(
        "--com-plano",
        action="store_true",
        help="Ativa o planejamento explícito antes do loop de ferramentas.",
    )
    parser.add_argument(
        "--tier-planner",
        choices=["fast", "smart"],
        default="smart",
        help="Tier do LLM planejador quando --com-plano está ativo (padrão: smart).",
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
