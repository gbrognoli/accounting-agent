"""Testes unitários do Agent Loop (AccountingAgent 0.2 — offline, sem chamar API)."""

from __future__ import annotations

from accounting_agent.agents import Decisao, Estado, executar_agente


def _d(acao: str, **kwargs: object) -> Decisao:
    return Decisao(pensamento="(teste)", acao=acao, **kwargs)  # type: ignore[arg-type]


def _roteiro(decisoes: list[Decisao]):
    fila = list(decisoes)

    def decisor(estado: Estado) -> Decisao:
        return fila.pop(0) if len(fila) > 1 else fila[0]

    return decisor


LANCAMENTO_A = {
    "debito": "4.1.2",
    "credito": "1.1.2",
    "valor": 2500.0,
    "historico": "Aluguel de novembro/2026",
    "justificativa": "Despesa com aluguel paga via banco.",
}


def test_cenario_sucesso() -> None:
    decisoes = [
        _d("consultar_plano_de_contas", termo="aluguel"),
        _d("consultar_plano_de_contas", termo="bancos"),
        _d("registrar_lancamento", **LANCAMENTO_A),
        _d("finalizar", resposta_final="Lançado com sucesso."),
    ]
    estado = executar_agente("Paguei o aluguel", _roteiro(decisoes), verbose=False)
    assert estado.status == "concluido"
    assert estado.motivo_parada == "concluido"
    assert estado.iteracao == 4
    assert estado.lancamento is not None
    assert estado.lancamento.debito == "4.1.2"
    assert estado.lancamento.credito == "1.1.2"


def test_cenario_finalizar_cedo_recusado_e_recuperado() -> None:
    decisoes = [
        _d("finalizar", resposta_final="Terminei antes da hora."),
        _d("consultar_plano_de_contas", termo="aluguel"),
        _d("registrar_lancamento", **LANCAMENTO_A),
        _d("finalizar", resposta_final="Agora sim, concluído."),
    ]
    estado = executar_agente("Paguei o aluguel", _roteiro(decisoes), verbose=False)
    assert estado.status == "concluido"
    assert estado.motivo_parada == "concluido"
    assert "finalizar recusado" in estado.passos[0][1]
    assert estado.erros_seguidos == 0


def test_cenario_limite_de_iteracoes() -> None:
    termos = ["aluguel", "bancos", "caixa", "clientes", "fornecedores", "receita", "material"]
    decisoes = [_d("consultar_plano_de_contas", termo=t) for t in termos]
    estado = executar_agente("Loop longo", _roteiro(decisoes), max_iteracoes=6, verbose=False)
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "limite_de_iteracoes"
    assert estado.iteracao == 6


def test_cenario_sem_progresso() -> None:
    decisoes = [_d("consultar_plano_de_contas", termo="aluguel")]
    estado = executar_agente("Repetição", _roteiro(decisoes), verbose=False)
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "sem_progresso"
    assert estado.iteracao == 2


def test_cenario_erros_repetidos() -> None:
    decisoes = [
        _d("registrar_lancamento", debito="9.9.9", credito="1.1.2", valor=100.0, historico="X"),
        _d("registrar_lancamento", debito="8.8.8", credito="1.1.2", valor=100.0, historico="Y"),
    ]
    estado = executar_agente("Contas erradas", _roteiro(decisoes), max_erros=2, verbose=False)
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "erros_repetidos"
    assert estado.erros_seguidos == 2


def test_cenario_aguardando_aprovacao_humana() -> None:
    decisoes = [
        _d("consultar_plano_de_contas", termo="aluguel"),
        _d(
            "registrar_lancamento",
            debito="4.1.2",
            credito="1.1.2",
            valor=25_000.0,
            historico="Aluguel alto",
        ),
    ]
    estado = executar_agente(
        "Aluguel acima do limite",
        _roteiro(decisoes),
        limite_aprovacao=10_000.0,
        verbose=False,
    )
    assert estado.status == "pausado"
    assert estado.motivo_parada == "aguardando_aprovacao"
    assert estado.lancamento is None


def test_cenario_orcamento_tokens_excedido() -> None:
    def decisor_com_muitos_tokens(estado: Estado) -> Decisao:
        estado.registrar_uso(tokens_entrada=12_000, tokens_saida=9_000, custo=0.04)
        return _d("consultar_plano_de_contas", termo="aluguel")

    estado = executar_agente(
        "Estouro de orçamento",
        decisor_com_muitos_tokens,
        max_tokens=20_000,
        verbose=False,
    )
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "orcamento_excedido"
    assert estado.tokens_totais == 21_000


def test_erro_de_formato_do_modelo_entra_como_erro_e_interrompe() -> None:
    def decisor_quebrado(estado: Estado) -> Decisao:
        raise ValueError("JSON malformado")

    estado = executar_agente("Erro de parsing", decisor_quebrado, max_erros=2, verbose=False)
    assert estado.status == "interrompido"
    assert estado.motivo_parada == "erros_repetidos"
    assert estado.iteracao == 2
    assert "saída inválida do modelo" in estado.passos[0][1]


def test_recuperacao_apos_um_erro_de_ferramenta() -> None:
    decisoes = [
        _d("consultar_plano_de_contas", termo="termo_que_nao_existe"),
        _d("consultar_plano_de_contas", termo="aluguel"),
        _d("registrar_lancamento", **LANCAMENTO_A),
        _d("finalizar", resposta_final="Recuperado e lançado."),
    ]
    estado = executar_agente("Recuperação", _roteiro(decisoes), max_erros=2, verbose=False)
    assert estado.status == "concluido"
    assert estado.motivo_parada == "concluido"
    assert estado.passos[0][1].startswith("ERRO:")
    assert estado.lancamento is not None
