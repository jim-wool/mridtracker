from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class AppConfig:
    llm_provider: str
    gemini_api_key: str
    gemini_model: str
    llm_timeout: int
    database_url: str


def get_config() -> AppConfig:
    secret_key = ""
    secret_model = ""
    try:
        import streamlit as st

        if hasattr(st, "secrets"):
            secret_key = str(st.secrets.get("GEMINI_API_KEY", "") or "")
            secret_model = str(st.secrets.get("GEMINI_MODEL", "") or "")
    except Exception:
        secret_key = ""
        secret_model = ""

    api_key = (os.getenv("GEMINI_API_KEY") or secret_key).strip()
    model = (os.getenv("GEMINI_MODEL") or secret_model or "gemini-2.5-flash").strip()
    provider = (os.getenv("LLM_PROVIDER") or "gemini").strip().lower()

    raw_timeout = os.getenv("LLM_TIMEOUT", "60").strip()
    try:
        timeout = max(5, int(raw_timeout))
    except ValueError:
        timeout = 60

    default_db = f"sqlite:///{(PROJECT_ROOT / 'mridtracker.db').as_posix()}"
    database_url = (os.getenv("DATABASE_URL") or default_db).strip()

    return AppConfig(
        llm_provider=provider,
        gemini_api_key=api_key,
        gemini_model=model,
        llm_timeout=timeout,
        database_url=database_url,
    )
