"""Testes unitários de configuração e roteamento multi-provedor (offline, sem chamar API)."""

from __future__ import annotations

import pytest
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

from accounting_agent.config import Settings
from accounting_agent.llm.client import ConfiguracaoLLMError, get_llm


def test_settings_nao_expoe_chaves_em_repr() -> None:
    cfg = Settings(
        openrouter_api_key="sk-or-segredo-teste",
        anthropic_api_key="sk-ant-segredo-teste",
    )
    texto = repr(cfg)
    assert "sk-or-segredo-teste" not in texto
    assert "sk-ant-segredo-teste" not in texto


def test_get_llm_tier_fast_usa_openrouter() -> None:
    cfg = Settings(
        openrouter_api_key="sk-or-fake-key",
        openrouter_model="openai/gpt-4o-mini",
        openrouter_base_url="https://openrouter.ai/api/v1",
    )
    llm = get_llm(tier="fast", settings=cfg)
    assert isinstance(llm, ChatOpenAI)
    assert llm.model_name == "openai/gpt-4o-mini"


def test_get_llm_tier_smart_usa_anthropic() -> None:
    cfg = Settings(
        anthropic_api_key="sk-ant-fake-key",
        anthropic_model="claude-sonnet-4-6",
    )
    llm = get_llm(tier="smart", settings=cfg)
    assert isinstance(llm, ChatAnthropic)
    assert llm.model == "claude-sonnet-4-6"


def test_get_llm_falha_quando_chave_ausente() -> None:
    cfg = Settings(openrouter_api_key=None, anthropic_api_key=None)
    with pytest.raises(ConfiguracaoLLMError, match="OPENROUTER_API_KEY"):
        get_llm(tier="fast", settings=cfg)
    with pytest.raises(ConfiguracaoLLMError, match="ANTHROPIC_API_KEY"):
        get_llm(tier="smart", settings=cfg)
