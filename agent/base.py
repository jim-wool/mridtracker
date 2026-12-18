from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ChatMessage:
    role: str
    content: str


@dataclass(frozen=True)
class ToolCallRequest:
    name: str
    arguments: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class ProviderResponse:
    text: str
    tool_calls: list[ToolCallRequest] = field(default_factory=list)
    raw_meta: dict[str, object] = field(default_factory=dict)


class LLMProviderError(RuntimeError):
    """Base error for LLM provider failures (free-tier safe)."""


class RateLimitError(LLMProviderError):
    """Raised when Gemini free-tier rate limits or quotas are exceeded."""


class InvalidCredentialsError(LLMProviderError):
    """Raised when API key is missing or invalid."""


class ProviderUnavailableError(LLMProviderError):
    """Raised on network timeouts or service outages."""


class BaseLLMProvider(ABC):
    @abstractmethod
    def generate_response(
        self,
        *,
        system_instruction: str,
        messages: list[ChatMessage],
        tools: list[dict[str, object]] | None = None,
    ) -> ProviderResponse:
        raise NotImplementedError

    @abstractmethod
    def check_connection(self) -> tuple[bool, str]:
        raise NotImplementedError

    @abstractmethod
    def get_provider_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_model_name(self) -> str:
        raise NotImplementedError
