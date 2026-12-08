"""Plano de contas simplificado do Desafio do Ciclo 1 e ferramenta de consulta."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from accounting_agent.tools.errors import ErroFerramenta


@dataclass(frozen=True)
class ContaContabil:
    """Representa uma conta do plano de contas."""

    codigo: str
    nome: str
    grupo: str


# Plano de contas oficial do Desafio do Ciclo 1 (PDF, p. 2).
# O agente deve consultá-lo via ferramenta — nunca colado no prompt.
PLANO_DE_CONTAS_DESAFIO_1: dict[str, ContaContabil] = {
    "1.1.1": ContaContabil("1.1.1", "Caixa", "Ativo"),
    "1.1.2": ContaContabil("1.1.2", "Bancos conta movimento", "Ativo"),
    "1.1.3": ContaContabil("1.1.3", "Clientes (duplicatas a receber)", "Ativo"),
    "2.1.1": ContaContabil("2.1.1", "Fornecedores", "Passivo"),
    "3.1.1": ContaContabil("3.1.1", "Receita de serviços", "Receita"),
    "4.1.1": ContaContabil("4.1.1", "Despesa com material de escritório", "Despesa"),
    "4.1.2": ContaContabil("4.1.2", "Despesa com aluguel", "Despesa"),
}

_STOPWORDS = {"de", "da", "do", "das", "dos", "com", "em", "a", "o", "as", "os", "por", "para"}
_TERMOS_LISTAR_TUDO = {"*", "todos", "todas", "listar", "tudo", "plano"}


def normalizar_texto(texto: str) -> str:
    """Remove acentos e normaliza caixa/espaços para busca resiliente."""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sem_acento.lower().strip()


def _extrair_tokens(texto_normalizado: str) -> list[str]:
    """Extrai palavras/códigos limpos ignorando vírgulas, chaves e pontuação residual."""
    if "*" in texto_normalizado:
        return ["*"]
    return re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)*", texto_normalizado)


def _formatar_conta(conta: ContaContabil) -> str:
    return f"{conta.codigo} - {conta.nome} ({conta.grupo})"


def consultar_plano_de_contas(
    termo: str,
    plano: dict[str, ContaContabil] | None = None,
) -> str:
    """Busca contas no plano de contas por código, nome ou grupo.

    Aceita ``"todos"`` ou ``"*"`` para listar todas as contas disponíveis.
    Dispara ``ErroFerramenta`` quando o termo está vazio ou não há correspondência.
    """
    catalogo = plano if plano is not None else PLANO_DE_CONTAS_DESAFIO_1
    termo_n = normalizar_texto(termo)
    tokens = _extrair_tokens(termo_n)
    if not tokens:
        raise ErroFerramenta("informe um termo de busca (ou 'todos' para listar o plano)")

    if termo_n in _TERMOS_LISTAR_TUDO or any(t in _TERMOS_LISTAR_TUDO for t in tokens):
        return "; ".join(_formatar_conta(c) for c in catalogo.values())

    termo_limpo = " ".join(tokens)

    # 1. Busca direta por substring limpa em código, nome ou grupo
    achados = [
        _formatar_conta(c)
        for c in catalogo.values()
        if termo_limpo in normalizar_texto(c.codigo)
        or termo_limpo in normalizar_texto(c.nome)
        or termo_limpo in normalizar_texto(c.grupo)
    ]

    # 2. Fallback por palavras relevantes (ex.: "aluguel, despesa, banco" ou "despesa de aluguel")
    if not achados:
        palavras = [p for p in tokens if len(p) >= 3 and p not in _STOPWORDS]
        if palavras:
            achados = [
                _formatar_conta(c)
                for c in catalogo.values()
                if any(
                    p in normalizar_texto(c.codigo)
                    or p in normalizar_texto(c.nome)
                    or p in normalizar_texto(c.grupo)
                    for p in palavras
                )
            ]

    if not achados:
        raise ErroFerramenta(f"nenhuma conta encontrada para '{termo}'")

    return "; ".join(achados)
