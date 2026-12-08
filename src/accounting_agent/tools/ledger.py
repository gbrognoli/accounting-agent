"""Registro de lançamentos contábeis e validação determinística em partidas dobradas."""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, Field

from accounting_agent.tools.chart_of_accounts import (
    PLANO_DE_CONTAS_DESAFIO_1,
    ContaContabil,
)
from accounting_agent.tools.errors import ErroFerramenta


class Partida(BaseModel):
    """Uma linha individual (débito ou crédito) de um lançamento contábil."""

    conta: str
    tipo: Literal["debito", "credito"]
    valor: float


class LancamentoContabil(BaseModel):
    """Lançamento em partidas dobradas já validado deterministicamente."""

    debito: str
    debito_nome: str
    credito: str
    credito_nome: str
    valor: float
    historico: str
    justificativa: str
    partidas: list[Partida] = Field(default_factory=list)


def validar_partidas_dobradas(
    partidas: list[Partida],
    plano: dict[str, ContaContabil] | None = None,
) -> None:
    """Validação determinística (código puro, sem LLM) de partidas dobradas.

    Regras verificadas:
    1. Deve existir ao menos uma partida de débito e uma de crédito.
    2. Todas as contas devem existir no plano de contas.
    3. Todos os valores devem ser finitos e maiores que zero.
    4. A soma dos débitos deve ser exatamente igual à soma dos créditos (em centavos).
    """
    catalogo = plano if plano is not None else PLANO_DE_CONTAS_DESAFIO_1

    if len(partidas) < 2:
        raise ErroFerramenta("o lançamento deve conter ao menos um débito e um crédito")

    total_debitos_centavos = 0
    total_creditos_centavos = 0

    for partida in partidas:
        if partida.conta not in catalogo:
            raise ErroFerramenta(f"conta inexistente no plano de contas: '{partida.conta}'")
        if not math.isfinite(partida.valor) or partida.valor <= 0:
            raise ErroFerramenta("o valor de cada partida deve ser maior que zero")

        centavos = round(partida.valor * 100)
        if partida.tipo == "debito":
            total_debitos_centavos += centavos
        else:
            total_creditos_centavos += centavos

    if total_debitos_centavos == 0 or total_creditos_centavos == 0:
        raise ErroFerramenta("o lançamento precisa ter partidas de débito e de crédito")

    if total_debitos_centavos != total_creditos_centavos:
        raise ErroFerramenta(
            "partidas dobradas inválidas: total de débitos "
            f"(R$ {total_debitos_centavos / 100:.2f}) difere do total de créditos "
            f"(R$ {total_creditos_centavos / 100:.2f})"
        )


def registrar_lancamento(
    debito: str | None,
    credito: str | None,
    valor: float | None,
    historico: str | None,
    justificativa: str | None = None,
    plano: dict[str, ContaContabil] | None = None,
) -> LancamentoContabil:
    """Valida deterministicamente os campos e devolve um ``LancamentoContabil``."""
    catalogo = plano if plano is not None else PLANO_DE_CONTAS_DESAFIO_1

    codigo_debito = (debito or "").strip()
    codigo_credito = (credito or "").strip()

    if not codigo_debito or codigo_debito not in catalogo:
        raise ErroFerramenta(f"conta de débito inexistente no plano: '{debito}'")
    if not codigo_credito or codigo_credito not in catalogo:
        raise ErroFerramenta(f"conta de crédito inexistente no plano: '{credito}'")
    if codigo_debito == codigo_credito:
        raise ErroFerramenta(
            f"conta de débito e crédito não podem ser iguais ('{codigo_debito}')"
        )
    if valor is None or not math.isfinite(valor) or valor <= 0:
        raise ErroFerramenta("o valor do lançamento deve ser maior que zero")

    texto_historico = (historico or "").strip()
    if not texto_historico:
        raise ErroFerramenta("informe o histórico do lançamento contábil")

    valor_arredondado = round(float(valor), 2)
    partidas = [
        Partida(conta=codigo_debito, tipo="debito", valor=valor_arredondado),
        Partida(conta=codigo_credito, tipo="credito", valor=valor_arredondado),
    ]
    validar_partidas_dobradas(partidas, plano=catalogo)

    texto_justificativa = (justificativa or "").strip() or (
        f"Débito em {catalogo[codigo_debito].nome} e crédito em {catalogo[codigo_credito].nome}."
    )

    return LancamentoContabil(
        debito=codigo_debito,
        debito_nome=catalogo[codigo_debito].nome,
        credito=codigo_credito,
        credito_nome=catalogo[codigo_credito].nome,
        valor=valor_arredondado,
        historico=texto_historico,
        justificativa=texto_justificativa,
        partidas=partidas,
    )
