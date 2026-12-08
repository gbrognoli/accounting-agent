"""Testes unitários do Planejamento Explícito (validação determinística e integração no loop)."""

from __future__ import annotations

import pytest

from accounting_agent.agents import (
    Decisao,
    ErroPlanejamento,
    Estado,
    EtapaPlano,
    PlanoExecucao,
    executar_agente,
    formatar_plano_para_log,
    montar_mensagens,
    validar_plano,
)


def _plano_valido() -> PlanoExecucao:
    return PlanoExecucao(
        objetivo="Registrar pagamento de aluguel de R$ 2.500,00 via banco",
        estrategia="Identificar contas de despesa e banco e registrar partida dobrada.",
        etapas=[
            EtapaPlano(
                ordem=1,
                descricao="Consultar a conta de despesa com aluguel e a conta bancária.",
                ferramenta_prevista="consultar_plano_de_contas",
                motivo="Obter os códigos exatos do plano de contas antes de lançar.",
            ),
            EtapaPlano(
                ordem=2,
                descricao="Registrar o lançamento contábil em partidas dobradas.",
                ferramenta_prevista="registrar_lancamento",
                motivo="Validar débito == crédito e gravar o lançamento oficial.",
            ),
            EtapaPlano(
                ordem=3,
                descricao="Apresentar o lançamento final com justificativa curta.",
                ferramenta_prevista="nenhuma",
                motivo="Entregar resposta clara após confirmação do registro.",
            ),
        ],
    )


def test_validar_plano_aceita_plano_coerente() -> None:
    plano = validar_plano(_plano_valido())
    assert len(plano.etapas) == 3
    assert [e.ordem for e in plano.etapas] == [1, 2, 3]


def test_validar_plano_rejeita_registro_antes_da_consulta() -> None:
    plano_invertido = PlanoExecucao(
        objetivo="Teste invertido",
        estrategia="Registrar primeiro",
        etapas=[
            EtapaPlano(
                ordem=1,
                descricao="Registrar o lançamento direto.",
                ferramenta_prevista="registrar_lancamento",
                motivo="Tentar pular consulta.",
            ),
            EtapaPlano(
                ordem=2,
                descricao="Consultar plano depois.",
                ferramenta_prevista="consultar_plano_de_contas",
                motivo="Conferir depois.",
            ),
        ],
    )
    with pytest.raises(ErroPlanejamento, match="antes do registro"):
        validar_plano(plano_invertido)


def test_validar_plano_rejeita_falta_de_consulta() -> None:
    plano_sem_consulta = PlanoExecucao(
        objetivo="Sem consulta",
        estrategia="Sem consultar",
        etapas=[
            EtapaPlano(
                ordem=1,
                descricao="Registrar lançamento.",
                ferramenta_prevista="registrar_lancamento",
                motivo="Registro.",
            ),
            EtapaPlano(
                ordem=2,
                descricao="Finalizar.",
                ferramenta_prevista="nenhuma",
                motivo="Resumo.",
            ),
        ],
    )
    with pytest.raises(ErroPlanejamento, match="falta etapa de consulta"):
        validar_plano(plano_sem_consulta)


def test_montar_mensagens_inclui_plano_quando_presente() -> None:
    estado = Estado(objetivo="Paguei o aluguel", plano=_plano_valido())
    mensagens = montar_mensagens(estado)
    assert any("Plano de execução aprovado" in conteudo for _, conteudo in mensagens)


def test_formatar_plano_para_log_exibe_etapas_ordenadas() -> None:
    texto = formatar_plano_para_log(_plano_valido())
    assert "=== Plano Explícito de Execução ===" in texto
    assert "1. [pendente] (consultar_plano_de_contas)" in texto
    assert "2. [pendente] (registrar_lancamento)" in texto


def test_executar_agente_com_planejador_registra_plano_antes_do_loop() -> None:
    decisoes = [
        Decisao(pensamento="Consultar contas", acao="consultar_plano_de_contas", termo="todos"),
        Decisao(
            pensamento="Registrar",
            acao="registrar_lancamento",
            debito="4.1.2",
            credito="1.1.2",
            valor=2500.0,
            historico="Aluguel novembro/2026",
            justificativa="Despesa de aluguel paga via banco.",
        ),
        Decisao(pensamento="Finalizar", acao="finalizar", resposta_final="Concluído."),
    ]
    fila = list(decisoes)

    estado = executar_agente(
        "Pagamento do aluguel de novembro de 2026, R$ 2.500,00, por transferência bancária.",
        lambda _: fila.pop(0),
        planejador=lambda _: _plano_valido(),
        verbose=False,
    )
    assert estado.plano is not None
    assert estado.status == "concluido"
    assert estado.lancamento is not None
    assert estado.lancamento.debito == "4.1.2"
    assert estado.lancamento.credito == "1.1.2"


def test_executar_agente_encerra_limpo_quando_planejamento_falha() -> None:
    def planejador_falho(_: Estado) -> PlanoExecucao:
        raise ErroPlanejamento("modelo gerou plano incoerente")

    estado = executar_agente(
        "Operação teste",
        lambda _: Decisao(pensamento="nunca chamado", acao="finalizar"),
        planejador=planejador_falho,
        verbose=False,
    )
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "falha_no_planejamento"
    assert estado.plano is None
