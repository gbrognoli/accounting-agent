"""Testes unitários do Agent Loop com Function Calling nativo (v0.3 — offline)."""

from __future__ import annotations

from langchain_core.messages import AIMessage, BaseMessage

from accounting_agent.agents import (
    ErroPlanejamento,
    Estado,
    EtapaPlano,
    PlanoExecucao,
    executar_agente_com_tools,
    extrair_texto_mensagem,
)


def _tc(nome: str, args: dict[str, object], call_id: str) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": nome, "args": args, "id": call_id}])


def _roteiro(respostas: list[AIMessage]):
    fila = list(respostas)

    def invocador(mensagens: list[BaseMessage]) -> AIMessage:
        return fila.pop(0) if len(fila) > 1 else fila[0]

    return invocador


ARGS_ALUGUEL = {
    "debito": "4.1.2",
    "credito": "1.1.2",
    "valor": 2500.0,
    "historico": "Pagamento de aluguel do escritório — nov/2026",
    "justificativa": "Débito em Despesa com aluguel e crédito em Bancos conta movimento.",
}


def _plano_aluguel() -> PlanoExecucao:
    return PlanoExecucao(
        objetivo="Lançar aluguel de nov/2026",
        estrategia="Consultar contas e registrar partida dobrada.",
        etapas=[
            EtapaPlano(
                ordem=1,
                descricao="Interpretar a operação.",
                ferramenta_prevista="nenhuma",
                motivo="Entender valor e meio de pagamento.",
            ),
            EtapaPlano(
                ordem=2,
                descricao="Consultar contas no plano.",
                ferramenta_prevista="consultar_plano_de_contas",
                motivo="Obter códigos exatos.",
            ),
            EtapaPlano(
                ordem=3,
                descricao="Registrar lançamento.",
                ferramenta_prevista="registrar_lancamento",
                motivo="Validar e gravar.",
            ),
            EtapaPlano(
                ordem=4,
                descricao="Apresentar resumo final.",
                ferramenta_prevista="nenhuma",
                motivo="Entregar resposta ao usuário.",
            ),
        ],
    )


def test_tool_loop_sucesso_com_plano_atualiza_status_das_etapas() -> None:
    respostas = [
        _tc("consultar_plano_de_contas", {"termo": "todos"}, "call_1"),
        _tc("registrar_lancamento", ARGS_ALUGUEL, "call_2"),
        AIMessage(content="Lançamento concluído: D 4.1.2 / C 1.1.2 — R$ 2.500,00."),
    ]
    estado = executar_agente_com_tools(
        "Pagamento do aluguel de novembro de 2026, R$ 2.500,00, por transferência bancária.",
        invocador=_roteiro(respostas),
        planejador=lambda _: _plano_aluguel(),
        verbose=False,
    )
    assert estado.status == "concluido"
    assert estado.motivo_parada == "concluido"
    assert estado.lancamento is not None
    assert estado.lancamento.debito == "4.1.2"
    assert estado.lancamento.credito == "1.1.2"
    assert estado.plano is not None
    assert all(e.status == "concluida" for e in estado.plano.etapas)


def test_tool_loop_recusa_finalizar_cedo_e_recupera() -> None:
    respostas = [
        AIMessage(content="Já terminei sem chamar nada!"),
        _tc("consultar_plano_de_contas", {"termo": "todos"}, "call_1"),
        _tc("registrar_lancamento", ARGS_ALUGUEL, "call_2"),
        AIMessage(content="Lançamento registrado corretamente."),
    ]
    estado = executar_agente_com_tools(
        "Pagamento do aluguel",
        invocador=_roteiro(respostas),
        verbose=False,
    )
    assert estado.status == "concluido"
    assert estado.iteracao == 4
    assert "finalizar recusado" in estado.passos[0][1]


def test_tool_loop_limite_de_iteracoes() -> None:
    respostas = [
        _tc("consultar_plano_de_contas", {"termo": t}, f"call_{i}")
        for i, t in enumerate(["aluguel", "bancos", "caixa", "clientes", "receita", "material"])
    ]
    estado = executar_agente_com_tools(
        "Loop longo",
        invocador=_roteiro(respostas),
        max_iteracoes=6,
        verbose=False,
    )
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "limite_de_iteracoes"
    assert estado.iteracao == 6


def test_tool_loop_sem_progresso_com_tool_calls_repetidas() -> None:
    respostas = [_tc("consultar_plano_de_contas", {"termo": "aluguel"}, "call_1")]
    estado = executar_agente_com_tools(
        "Repetição",
        invocador=_roteiro(respostas),
        verbose=False,
    )
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "sem_progresso"
    assert estado.iteracao == 2


def test_tool_loop_erros_repetidos_e_ferramenta_desconhecida() -> None:
    respostas = [
        _tc("ferramenta_inexistente", {"x": 1}, "call_1"),
        _tc("registrar_lancamento", {**ARGS_ALUGUEL, "debito": "9.9.9"}, "call_2"),
    ]
    estado = executar_agente_com_tools(
        "Erros seguidos",
        invocador=_roteiro(respostas),
        max_erros=2,
        verbose=False,
    )
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "erros_repetidos"
    assert "ferramenta desconhecida" in estado.passos[0][1]


def test_tool_loop_pausa_aprovacao_humana_acima_do_limite() -> None:
    respostas = [
        _tc("consultar_plano_de_contas", {"termo": "todos"}, "call_1"),
        _tc("registrar_lancamento", {**ARGS_ALUGUEL, "valor": 15_000.0}, "call_2"),
    ]
    estado = executar_agente_com_tools(
        "Valor alto",
        invocador=_roteiro(respostas),
        limite_aprovacao=10_000.0,
        verbose=False,
    )
    assert estado.status == "pausado"
    assert estado.motivo_parada == "aguardando_aprovacao"
    assert estado.lancamento is None


def test_tool_loop_orcamento_tokens_excedido() -> None:
    msg_cara = AIMessage(
        content="",
        tool_calls=[{"name": "consultar_plano_de_contas", "args": {"termo": "aluguel"}, "id": "c1"}],
        usage_metadata={"input_tokens": 15_000, "output_tokens": 6_000, "total_tokens": 21_000},
    )
    estado = executar_agente_com_tools(
        "Estouro de tokens",
        invocador=_roteiro([msg_cara]),
        max_tokens=20_000,
        verbose=False,
    )
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "orcamento_excedido"
    assert estado.tokens_totais == 21_000


def test_tool_loop_falha_no_planejamento_encerra_limpo() -> None:
    def planejador_falho(_: Estado) -> PlanoExecucao:
        raise ErroPlanejamento("plano inválido")

    estado = executar_agente_com_tools(
        "Falha no plano",
        invocador=_roteiro([AIMessage(content="não deve rodar")]),
        planejador=planejador_falho,
        verbose=False,
    )
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "falha_no_planejamento"


def test_extrair_texto_mensagem_suporta_blocos_anthropic() -> None:
    msg = AIMessage(
        content=[
            {"type": "text", "text": "Linha 1"},
            {"type": "tool_use", "id": "t1", "name": "consultar_plano_de_contas", "input": {}},
            {"type": "text", "text": "Linha 2"},
        ]
    )
    assert extrair_texto_mensagem(msg) == "Linha 1\nLinha 2"
