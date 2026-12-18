from __future__ import annotations

from agent.base import BaseLLMProvider
from agent.gemini_provider import GeminiProvider
from utils.config import AppConfig, get_config


def create_llm_provider(config: AppConfig | None = None) -> BaseLLMProvider:
    cfg = config or get_config()
    if cfg.llm_provider == "gemini":
        return GeminiProvider(
            api_key=cfg.gemini_api_key,
            model_name=cfg.gemini_model,
            timeout_seconds=cfg.llm_timeout,
        )
    raise ValueError(f"Fournisseur LLM non pris en charge : {cfg.llm_provider}")
