"""Modelos de decisão e estado do Agent Loop (AccountingAgent 0.2 — Aula 2)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, Field

from accounting_agent.agents.planner import PlanoExecucao
from accounting_agent.tools.ledger import LancamentoContabil

AcaoAgente = Literal["consultar_plano_de_contas", "registrar_lancamento", "finalizar"]
StatusAgente = Literal["em_andamento", "concluido", "interrompido", "pausado"]


class Decisao(BaseModel):
    """Ação estruturada que o LLM propõe a cada volta do Agent Loop."""

    pensamento: str = Field(
        description="Raciocínio curto explicando por que esta ação é o próximo passo."
    )
    acao: AcaoAgente = Field(
        description=(
            "Nome da ação a executar: 'consultar_plano_de_contas', "
            "'registrar_lancamento' ou 'finalizar'."
        )
    )
    termo: str | None = Field(
        default=None,
        description="Termo de busca (ou 'todos') quando acao='consultar_plano_de_contas'.",
    )
    debito: str | None = Field(
        default=None,
        description="Código da conta de débito (ex.: '4.1.2') quando acao='registrar_lancamento'.",
    )
    credito: str | None = Field(
        default=None,
        description="Código da conta de crédito (ex.: '1.1.2') quando acao='registrar_lancamento'.",
    )
    valor: float | None = Field(
        default=None,
        description="Valor numérico positivo em reais quando acao='registrar_lancamento'.",
    )
    historico: str | None = Field(
        default=None,
        description="Descrição objetiva do lançamento quando acao='registrar_lancamento'.",
    )
    justificativa: str | None = Field(
        default=None,
        description="Justificativa contábil curta para o débito e o crédito escolhidos.",
    )
    resposta_final: str | None = Field(
        default=None,
        description="Resumo claro do lançamento entregue ao usuário quando acao='finalizar'.",
    )


@dataclass
class Estado:
    """Mantém o controle completo, histórico e observabilidade do Agent Loop."""

    objetivo: str
    passos: list[tuple[Decisao | None, str]] = field(default_factory=list)
    iteracao: int = 0
    status: StatusAgente = "em_andamento"
    motivo_parada: str | None = None
    erros_seguidos: int = 0
    plano: PlanoExecucao | None = None
    lancamento: LancamentoContabil | None = None
    resposta_final: str | None = None
    chamadas_ferramentas: list[list[dict[str, Any]]] = field(default_factory=list)

    # Observabilidade e orçamento (Desafio Extra da Aula 2)
    tokens_entrada: int = 0
    tokens_saida: int = 0
    custo_estimado: float = 0.0

    @property
    def tokens_totais(self) -> int:
        """Total acumulado de tokens (entrada + saída) nesta execução."""
        return self.tokens_entrada + self.tokens_saida

    def registrar(self, decisao: Decisao | None, resultado: str, erro: bool = False) -> None:
        """Registra uma volta do loop e atualiza o contador de erros consecutivos."""
        self.iteracao += 1
        self.passos.append((decisao, resultado))
        self.erros_seguidos = self.erros_seguidos + 1 if erro else 0

    def registrar_uso(
        self,
        tokens_entrada: int = 0,
        tokens_saida: int = 0,
        custo: float = 0.0,
    ) -> None:
        """Acumula tokens e custo estimado reportados pelo modelo."""
        self.tokens_entrada += max(0, int(tokens_entrada))
        self.tokens_saida += max(0, int(tokens_saida))
        self.custo_estimado = round(self.custo_estimado + max(0.0, float(custo)), 6)

    def repetiu_acao(self) -> bool:
        """Retorna True se as duas últimas decisões (v0.2) ou chamadas de tool (v0.3) repetiram."""
        if len(self.chamadas_ferramentas) >= 2:
            ultima_fc = self.chamadas_ferramentas[-1]
            penultima_fc = self.chamadas_ferramentas[-2]
            if ultima_fc and penultima_fc and ultima_fc == penultima_fc:
                return True
        if len(self.passos) < 2:
            return False
        ultima, penultima = self.passos[-1][0], self.passos[-2][0]
        if ultima is None or penultima is None:
            return False
        return ultima.model_dump(exclude={"pensamento"}) == penultima.model_dump(
            exclude={"pensamento"}
        )

    def registrar_volta_tools(
        self,
        chamadas: list[dict[str, Any]],
        observacao: str,
        erro: bool = False,
    ) -> None:
        """Registra uma volta do loop de Function Calling (v0.3)."""
        self.iteracao += 1
        self.chamadas_ferramentas.append(chamadas)
        self.passos.append((None, observacao))
        self.erros_seguidos = self.erros_seguidos + 1 if erro else 0

    def encerrar(self, status: StatusAgente, motivo: str) -> None:
        """Marca o estado final do loop com status e motivo auditável."""
        self.status = status
        self.motivo_parada = motivo
