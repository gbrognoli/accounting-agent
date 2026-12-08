"""Testes determinísticos do plano de contas e validação de partidas dobradas (offline)."""

from __future__ import annotations

import pytest

from accounting_agent.tools import (
    ErroFerramenta,
    Partida,
    consultar_plano_de_contas,
    registrar_lancamento,
    validar_partidas_dobradas,
)


def test_consultar_plano_encontra_por_nome_sem_acento() -> None:
    resultado = consultar_plano_de_contas("escritorio")
    assert "4.1.1" in resultado
    assert "Despesa com material de escritório" in resultado


def test_consultar_plano_lista_todas_as_contas() -> None:
    resultado = consultar_plano_de_contas("todos")
    for codigo in ("1.1.1", "1.1.2", "1.1.3", "2.1.1", "3.1.1", "4.1.1", "4.1.2"):
        assert codigo in resultado


def test_consultar_plano_fallback_por_frase() -> None:
    resultado = consultar_plano_de_contas("despesa de aluguel")
    assert "4.1.2" in resultado


def test_consultar_plano_lida_com_termos_separados_por_virgula() -> None:
    resultado = consultar_plano_de_contas("aluguel, despesa, caixa, banco")
    assert "4.1.2" in resultado
    assert "1.1.2" in resultado


def test_consultar_plano_lida_com_pontuacao_residual_no_termo() -> None:
    resultado = consultar_plano_de_contas("todos}]},")
    assert "4.1.2" in resultado
    assert "1.1.2" in resultado


def test_consultar_plano_dispara_erro_quando_nao_encontra() -> None:
    with pytest.raises(ErroFerramenta, match="nenhuma conta encontrada"):
        consultar_plano_de_contas("criptomoedas")


def test_registrar_lancamento_valido_operacao_a() -> None:
    lanc = registrar_lancamento(
        debito="4.1.2",
        credito="1.1.2",
        valor=2500.0,
        historico="Pagamento do aluguel do escritório nov/2026",
        justificativa="Despesa de aluguel quitada via transferência bancária.",
    )
    assert lanc.debito == "4.1.2"
    assert lanc.credito == "1.1.2"
    assert lanc.valor == 2500.0
    assert len(lanc.partidas) == 2


def test_registrar_lancamento_rejeita_conta_inexistente() -> None:
    with pytest.raises(ErroFerramenta, match="conta de débito inexistente"):
        registrar_lancamento("9.9.9", "1.1.2", 100.0, "Teste")


def test_registrar_lancamento_rejeita_contas_iguais() -> None:
    with pytest.raises(ErroFerramenta, match="não podem ser iguais"):
        registrar_lancamento("1.1.2", "1.1.2", 100.0, "Transferência inválida")


def test_registrar_lancamento_rejeita_valor_invalido() -> None:
    with pytest.raises(ErroFerramenta, match="maior que zero"):
        registrar_lancamento("4.1.2", "1.1.2", -50.0, "Valor negativo")


def test_registrar_lancamento_rejeita_historico_vazio() -> None:
    with pytest.raises(ErroFerramenta, match="histórico"):
        registrar_lancamento("4.1.2", "1.1.2", 100.0, "   ")


def test_validar_partidas_dobradas_rejeita_desbalanceamento() -> None:
    partidas = [
        Partida(conta="4.1.2", tipo="debito", valor=2500.0),
        Partida(conta="1.1.2", tipo="credito", valor=2400.0),
    ]
    with pytest.raises(ErroFerramenta, match="partidas dobradas inválidas"):
        validar_partidas_dobradas(partidas)
