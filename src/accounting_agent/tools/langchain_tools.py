"""Ferramentas formais do LangChain (@tool + Pydantic) para Function Calling (v0.3)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, Field

from accounting_agent.tools.chart_of_accounts import (
    PLANO_DE_CONTAS_DESAFIO_1,
    ContaContabil,
    consultar_plano_de_contas,
)
from accounting_agent.tools.ledger import registrar_lancamento

if TYPE_CHECKING:
    from accounting_agent.agents.state import Estado


class ConsultaPlanoInput(BaseModel):
    """Parâmetros de entrada da ferramenta consultar_plano_de_contas."""

    termo: str = Field(
        description=(
            "Palavra-chave simples para buscar contas (ex.: 'aluguel', 'bancos', 'caixa', "
            "'clientes', 'material') ou 'todos' para listar todas as contas disponíveis."
        )
    )


class RegistroLancamentoInput(BaseModel):
    """Parâmetros de entrada da ferramenta registrar_lancamento."""

    debito: str = Field(description="Código exato da conta de débito obtido no plano de contas.")
    credito: str = Field(description="Código exato da conta de crédito obtido no plano de contas.")
    valor: float = Field(description="Valor numérico positivo em reais (ex.: 2500.0).")
    historico: str = Field(description="Descrição clara e objetiva da operação contábil.")
    justificativa: str = Field(
        description=(
            "Justificativa contábil curta citando os nomes exatos das contas de débito e crédito."
        )
    )


def criar_ferramentas_contabeis(
    estado: Estado,
    plano: dict[str, ContaContabil] | None = None,
) -> list[BaseTool]:
    """Cria a lista de ferramentas LangChain vinculadas ao estado desta execução.

    Cada chamada usa uma instância isolada de ``estado`` (sem estado global compartilhado).
    As validações determinísticas continuam 100% no código Python puro.
    """
    catalogo = plano if plano is not None else PLANO_DE_CONTAS_DESAFIO_1

    def _consultar(termo: str) -> str:
        return consultar_plano_de_contas(termo, plano=catalogo)

    def _registrar(
        debito: str,
        credito: str,
        valor: float,
        historico: str,
        justificativa: str,
    ) -> str:
        lancamento = registrar_lancamento(
            debito=debito,
            credito=credito,
            valor=valor,
            historico=historico,
            justificativa=justificativa,
            plano=catalogo,
        )
        estado.lancamento = lancamento
        return (
            "Lançamento registrado e validado deterministicamente: "
            f"Débito {lancamento.debito} ({lancamento.debito_nome}) | "
            f"Crédito {lancamento.credito} ({lancamento.credito_nome}) | "
            f"Valor R$ {lancamento.valor:.2f} | "
            f"Histórico: {lancamento.historico}"
        )

    tool_consultar = StructuredTool.from_function(
        func=_consultar,
        name="consultar_plano_de_contas",
        description=(
            "Consulta o plano de contas oficial da empresa por palavra-chave ou 'todos'. "
            "Use antes de registrar qualquer lançamento para obter os códigos exatos."
        ),
        args_schema=ConsultaPlanoInput,
    )

    tool_registrar = StructuredTool.from_function(
        func=_registrar,
        name="registrar_lancamento",
        description=(
            "Valida deterministicamente partidas dobradas (débito == crédito e contas válidas) "
            "e registra o lançamento contábil oficial."
        ),
        args_schema=RegistroLancamentoInput,
    )

    return [tool_consultar, tool_registrar]
