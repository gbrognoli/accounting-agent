"""Configurações centrais do AccountingAgent carregadas a partir do ambiente (.env)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

ModelTier = Literal["fast", "smart"]


@dataclass(frozen=True)
class Settings:
    """Parâmetros de LLM e guardrails de execução do agente.

    Chaves de API usam ``repr=False`` para evitar vazamento acidental em logs.
    """

    default_tier: ModelTier = "fast"

    # Tier FAST (econômico / OpenRouter)
    openrouter_api_key: str | None = field(default=None, repr=False)
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "openai/gpt-4o-mini"

    # Tier SMART (raciocínio complexo / Anthropic Claude)
    anthropic_api_key: str | None = field(default=None, repr=False)
    anthropic_model: str = "claude-sonnet-4-6"

    # Travas determinísticas do Agent Loop (Aula 2)
    max_iteracoes: int = 6
    max_erros_seguidos: int = 2
    limite_aprovacao: float = 10_000.0
    max_tokens_orcamento: int = 20_000

    def has_key_for(self, tier: ModelTier) -> bool:
        """Verifica se existe chave configurada para o tier informado."""
        if tier == "fast":
            return bool(self.openrouter_api_key)
        if tier == "smart":
            return bool(self.anthropic_api_key)
        return False


def load_settings(env_file: str | Path | None = None) -> Settings:
    """Carrega variáveis do arquivo ``.env`` (se existir) e devolve ``Settings``."""
    load_dotenv(dotenv_path=env_file, override=False)

    raw_tier = os.getenv("LLM_DEFAULT_TIER", "fast").strip().lower()
    default_tier: ModelTier = "smart" if raw_tier == "smart" else "fast"

    return Settings(
        default_tier=default_tier,
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY") or None,
        openrouter_base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").strip(),
        openrouter_model=os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini").strip(),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY") or None,
        anthropic_model=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6").strip(),
        max_iteracoes=int(os.getenv("AGENT_MAX_ITERACOES", "6")),
        max_erros_seguidos=int(os.getenv("AGENT_MAX_ERROS_SEGUIDOS", "2")),
        limite_aprovacao=float(os.getenv("AGENT_LIMITE_APROVACAO", "10000.0")),
        max_tokens_orcamento=int(os.getenv("AGENT_MAX_TOKENS_ORCAMENTO", "20000")),
    )
