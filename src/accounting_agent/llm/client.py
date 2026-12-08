"""Fábrica multi-provedor de LLMs (OpenRouter para tier 'fast' e Anthropic para tier 'smart')."""

from __future__ import annotations

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from accounting_agent.config import ModelTier, Settings, load_settings


class ConfiguracaoLLMError(RuntimeError):
    """Erro disparado quando falta chave ou configuração válida para o provedor escolhido."""


def get_llm(
    tier: ModelTier | None = None,
    settings: Settings | None = None,
    max_tokens: int = 1024,
    temperature: float | None = 0.0,
) -> BaseChatModel:
    """Instancia o modelo LangChain correspondente ao tier desejado.

    Estratégia híbrida (Aula 1/2 — modelos especializados por custo/complexidade):
    - ``tier="fast"``: usa OpenRouter (modelos econômicos/rápidos para testes e tarefas diretas).
    - ``tier="smart"``: usa Anthropic Claude (modelos mais capazes para planejamento/raciocínio).
    """
    cfg = settings or load_settings()
    selected_tier: ModelTier = tier or cfg.default_tier

    if selected_tier == "fast":
        if not cfg.openrouter_api_key:
            raise ConfiguracaoLLMError(
                "OPENROUTER_API_KEY não configurada no arquivo .env (necessária para tier='fast')."
            )
        kwargs: dict = {
            "model": cfg.openrouter_model,
            "api_key": cfg.openrouter_api_key,
            "base_url": cfg.openrouter_base_url,
            "max_tokens": max_tokens,
        }
        if temperature is not None:
            kwargs["temperature"] = temperature
        return ChatOpenAI(**kwargs)

    if selected_tier == "smart":
        if not cfg.anthropic_api_key:
            raise ConfiguracaoLLMError(
                "ANTHROPIC_API_KEY não configurada no arquivo .env (necessária para tier='smart')."
            )
        kwargs = {
            "model": cfg.anthropic_model,
            "api_key": cfg.anthropic_api_key,
            "max_tokens": max_tokens,
        }
        if temperature is not None:
            kwargs["temperature"] = temperature
        return ChatAnthropic(**kwargs)

    raise ValueError(f"Tier de LLM desconhecido: {selected_tier!r}. Use 'fast' ou 'smart'.")


def classificar_operacao_simples(
    descricao: str,
    tier: ModelTier | None = None,
    contexto_plano: str | None = None,
    temperature: float | None = None,
    settings: Settings | None = None,
) -> str:
    """Primeira cadeia LangChain (Aula 1): ``prompt | llm | StrOutputParser()``."""
    llm = get_llm(tier=tier, settings=settings, max_tokens=300, temperature=temperature)

    sistema = "Você é um contador brasileiro objetivo e claro."
    if contexto_plano:
        sistema += (
            "\n\n### PLANO DE CONTAS DISPONÍVEL\n"
            f"{contexto_plano}\n\n"
            "### INSTRUÇÃO\n"
            "Classifique a operação usando exclusivamente contas do plano acima, "
            "informando conta de débito, conta de crédito e valor."
        )

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", sistema),
            ("human", 'Classifique a operação contábil abaixo:\n"""{descricao}"""'),
        ]
    )
    chain = prompt | llm | StrOutputParser()
    return chain.invoke({"descricao": descricao})
