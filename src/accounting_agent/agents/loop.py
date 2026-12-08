"""Agent Loop com critérios de encerramento, defesa em profundidade e observabilidade."""

from __future__ import annotations

from collections.abc import Callable

from langchain_core.language_models.chat_models import BaseChatModel

from accounting_agent.agents.planner import (
    ErroPlanejamento,
    Planejador,
    formatar_plano_para_log,
    validar_plano,
)
from accounting_agent.agents.prompts import montar_mensagens
from accounting_agent.agents.state import Decisao, Estado
from accounting_agent.tools.chart_of_accounts import (
    PLANO_DE_CONTAS_DESAFIO_1,
    ContaContabil,
    consultar_plano_de_contas,
)
from accounting_agent.tools.errors import ErroFerramenta
from accounting_agent.tools.ledger import registrar_lancamento, validar_partidas_dobradas

Decisor = Callable[[Estado], Decisao]


def verificar_parada(
    estado: Estado,
    max_iteracoes: int = 6,
    max_erros: int = 2,
    max_tokens: int | None = 20_000,
    max_custo: float | None = None,
) -> str | None:
    """Avalia critérios determinísticos de encerramento do loop.

    Retorna o motivo da parada ou ``None`` para continuar executando.
    """
    if estado.iteracao >= max_iteracoes:
        return "limite_de_iteracoes"
    if estado.repetiu_acao():
        return "sem_progresso"
    if estado.erros_seguidos >= max_erros:
        return "erros_repetidos"
    if max_tokens is not None and estado.tokens_totais >= max_tokens:
        return "orcamento_excedido"
    if max_custo is not None and estado.custo_estimado >= max_custo:
        return "orcamento_excedido"
    return None


def executar_acao(
    decisao: Decisao,
    estado: Estado,
    plano: dict[str, ContaContabil] | None = None,
) -> str:
    """Camada 'Agir': o código executa e valida a ação proposta pelo modelo."""
    catalogo = plano if plano is not None else PLANO_DE_CONTAS_DESAFIO_1

    if decisao.acao == "consultar_plano_de_contas":
        return consultar_plano_de_contas(decisao.termo or "", plano=catalogo)

    if decisao.acao == "registrar_lancamento":
        lancamento = registrar_lancamento(
            debito=decisao.debito,
            credito=decisao.credito,
            valor=decisao.valor,
            historico=decisao.historico,
            justificativa=decisao.justificativa,
            plano=catalogo,
        )
        estado.lancamento = lancamento
        return (
            f"lançamento registrado e validado: "
            f"D {lancamento.debito} ({lancamento.debito_nome}) / "
            f"C {lancamento.credito} ({lancamento.credito_nome}) — "
            f"R$ {lancamento.valor:.2f}"
        )

    if decisao.acao == "finalizar":
        # Defesa em profundidade (Camada 2): só aceita encerrar se houver lançamento válido.
        if estado.lancamento is None:
            raise ErroFerramenta("finalizar recusado: nenhum lançamento foi registrado")
        validar_partidas_dobradas(estado.lancamento.partidas, plano=catalogo)
        estado.encerrar("concluido", "concluido")
        return decisao.resposta_final or "Lançamento contábil concluído com sucesso."

    raise ErroFerramenta(f"ação desconhecida: {decisao.acao}")


def criar_decisor_llm(
    llm: BaseChatModel,
    custo_por_milhao_entrada: float = 0.0,
    custo_por_milhao_saida: float = 0.0,
) -> Decisor:
    """Cria um decisor baseado em LLM real com saída estruturada (Pydantic) e contagem de tokens."""
    decisor_estruturado = llm.with_structured_output(Decisao, include_raw=True)

    def decidir(estado: Estado) -> Decisao:
        resposta = decisor_estruturado.invoke(montar_mensagens(estado))
        raw = resposta.get("raw")
        parsed = resposta.get("parsed")
        parsing_error = resposta.get("parsing_error")

        if raw is not None:
            usage = getattr(raw, "usage_metadata", None) or {}
            in_tok = int(usage.get("input_tokens", 0) or 0)
            out_tok = int(usage.get("output_tokens", 0) or 0)
            custo = (in_tok * custo_por_milhao_entrada + out_tok * custo_por_milhao_saida) / 1e6
            estado.registrar_uso(tokens_entrada=in_tok, tokens_saida=out_tok, custo=custo)

        if parsing_error is not None:
            raise ValueError(f"falha ao interpretar saída estruturada: {parsing_error}")
        if not isinstance(parsed, Decisao):
            raise TypeError("modelo não devolveu uma instância válida de Decisao")
        return parsed

    return decidir


def executar_agente(
    objetivo: str,
    decisor: Decisor,
    *,
    planejador: Planejador | None = None,
    max_iteracoes: int = 6,
    max_erros: int = 2,
    limite_aprovacao: float = 10_000.0,
    max_tokens: int | None = 20_000,
    max_custo: float | None = None,
    plano: dict[str, ContaContabil] | None = None,
    verbose: bool = True,
) -> Estado:
    """Executa o Agent Loop completo sob controle determinístico do código.

    Se ``planejador`` for fornecido, gera e valida um plano explícito ANTES da Volta 1.
    Ciclo por volta: Perceber -> Raciocinar -> Agir -> Observar -> Verificar parada.
    """
    estado = Estado(objetivo=objetivo)

    # 0. Planejar antes de agir (quando configurado)
    if planejador is not None:
        try:
            plano_gerado = validar_plano(planejador(estado))
            estado.plano = plano_gerado
            if verbose:
                print(formatar_plano_para_log(plano_gerado))
                print()
        except (ErroPlanejamento, Exception) as exc:  # noqa: BLE001 — falha de planejamento encerra limpo
            estado.registrar(None, f"ERRO DE PLANEJAMENTO: {exc}", erro=True)
            estado.encerrar("interrompido", "falha_no_planejamento")
            if verbose:
                print(f"[Planejamento] ERRO: {exc}")

    voltas_seguranca = 0

    while estado.status == "em_andamento":
        voltas_seguranca += 1
        if voltas_seguranca > 50:
            raise RuntimeError("Trava de segurança acionada: mais de 50 voltas sem encerrar.")

        # 1. Raciocinar: o modelo propõe a próxima ação estruturada
        try:
            decisao: Decisao | None = decisor(estado)
        except Exception as exc:  # noqa: BLE001 — qualquer falha do decisor vira observação no loop
            estado.registrar(
                None,
                f"ERRO: saída inválida do modelo ({type(exc).__name__}: {exc})",
                erro=True,
            )
            decisao = None

        # 2. Agir + 3. Observar
        if decisao is not None:
            if (
                decisao.acao == "registrar_lancamento"
                and decisao.valor is not None
                and decisao.valor > limite_aprovacao
            ):
                estado.registrar(
                    decisao,
                    f"PAUSA: valor R$ {decisao.valor:.2f} excede o limite de "
                    f"R$ {limite_aprovacao:.2f}, aguardando aprovação humana.",
                )
                estado.encerrar("pausado", "aguardando_aprovacao")
            else:
                try:
                    resultado = executar_acao(decisao, estado, plano=plano)
                    erro = False
                except ErroFerramenta as exc:
                    resultado = f"ERRO: {exc}"
                    erro = True
                estado.registrar(decisao, resultado, erro=erro)

        if verbose and estado.passos:
            ultima_decisao, ultimo_resultado = estado.passos[-1]
            acao_txt = ultima_decisao.acao if ultima_decisao else "saida_invalida"
            pensamento_txt = f" | pensamento: {ultima_decisao.pensamento}" if ultima_decisao else ""
            print(f"[Volta {estado.iteracao}] ação={acao_txt}{pensamento_txt}")
            print(f"          observação: {ultimo_resultado}")

        # 4. Verificar critérios determinísticos de parada
        if estado.status == "em_andamento":
            motivo = verificar_parada(
                estado,
                max_iteracoes=max_iteracoes,
                max_erros=max_erros,
                max_tokens=max_tokens,
                max_custo=max_custo,
            )
            if motivo is not None:
                estado.encerrar("interrompido", motivo)

    if verbose:
        print(
            f"\n=== Resumo ===\n"
            f"Status: {estado.status} | Motivo: {estado.motivo_parada} | "
            f"Voltas: {estado.iteracao} | Tokens: {estado.tokens_totais}"
        )
        if estado.lancamento:
            lanc = estado.lancamento
            print(
                f"Lançamento: D {lanc.debito} ({lanc.debito_nome}) / "
                f"C {lanc.credito} ({lanc.credito_nome}) | Valor: R$ {lanc.valor:.2f}\n"
                f"Histórico: {lanc.historico}\n"
                f"Justificativa: {lanc.justificativa}"
            )

    return estado
