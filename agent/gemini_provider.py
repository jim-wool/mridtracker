from __future__ import annotations

from typing import Any

from agent.base import (
    BaseLLMProvider,
    ChatMessage,
    InvalidCredentialsError,
    LLMProviderError,
    ProviderResponse,
    ProviderUnavailableError,
    RateLimitError,
    ToolCallRequest,
)


class GeminiProvider(BaseLLMProvider):
    """Google Gemini API provider using the official google-genai SDK (free-tier safe)."""

    def __init__(self, *, api_key: str, model_name: str, timeout_seconds: int = 60) -> None:
        self._api_key = (api_key or "").strip()
        self._model_name = (model_name or "gemini-2.5-flash").strip()
        self._timeout_seconds = timeout_seconds
        self._client: Any | None = None

    def get_provider_name(self) -> str:
        return "gemini"

    def get_model_name(self) -> str:
        return self._model_name

    def _get_client(self) -> Any:
        if not self._api_key:
            raise InvalidCredentialsError("Clé GEMINI_API_KEY manquante.")
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=self._api_key)
        return self._client

    def check_connection(self) -> tuple[bool, str]:
        if not self._api_key:
            return False, "Clé API Gemini non configurée."
        try:
            client = self._get_client()
            _ = list(client.models.list())
            return True, f"Connexion Gemini OK ({self._model_name})."
        except Exception as exc:
            return False, self._classify_error(exc).__str__()

    def generate_response(
        self,
        *,
        system_instruction: str,
        messages: list[ChatMessage],
        tools: list[dict[str, object]] | None = None,
    ) -> ProviderResponse:
        client = self._get_client()
        contents = [
            {
                "role": "user" if m.role == "user" else "model",
                "parts": [{"text": m.content}],
            }
            for m in messages[-12:]
        ]
        config: dict[str, Any] = {
            "system_instruction": system_instruction,
            "temperature": 0.3,
        }
        if tools:
            config["tools"] = tools

        try:
            response = client.models.generate_content(
                model=self._model_name,
                contents=contents,
                config=config,
            )
        except Exception as exc:
            raise self._classify_error(exc) from exc

        text = (getattr(response, "text", None) or "").strip()
        tool_calls: list[ToolCallRequest] = []
        raw_calls = getattr(response, "function_calls", None) or []
        for call in raw_calls:
            name = getattr(call, "name", "") or ""
            args = dict(getattr(call, "args", None) or {})
            if name:
                tool_calls.append(ToolCallRequest(name=name, arguments=args))

        if not text and not tool_calls:
            raise LLMProviderError("Réponse vide ou malformée reçue de Gemini.")

        return ProviderResponse(text=text, tool_calls=tool_calls)

    @staticmethod
    def _classify_error(exc: Exception) -> LLMProviderError:
        msg = str(exc).lower()
        if "429" in msg or "quota" in msg or "rate" in msg or "resource_exhausted" in msg:
            return RateLimitError("Quota ou limite de débit de l'offre gratuite Gemini atteinte.")
        if "api_key" in msg or "401" in msg or "403" in msg or "invalid" in msg:
            return InvalidCredentialsError("Clé API Gemini invalide ou non autorisée.")
        if "timeout" in msg or "timed out" in msg or "unavailable" in msg or "connection" in msg:
            return ProviderUnavailableError("Service Gemini temporairement indisponible ou délai dépassé.")
        return LLMProviderError(f"Erreur Gemini : {exc}")
