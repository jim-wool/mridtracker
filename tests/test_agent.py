from __future__ import annotations

import pytest

from agent.base import (
    BaseLLMProvider,
    ChatMessage,
    InvalidCredentialsError,
    ProviderResponse,
    ProviderUnavailableError,
    RateLimitError,
    ToolCallRequest,
)
from agent.gemini_provider import GeminiProvider
from agent.tools import execute_validated_tool
from services.auth_service import AuthorizationError


class MockProvider(BaseLLMProvider):
    def __init__(self, response: ProviderResponse) -> None:
        self._response = response

    def generate_response(self, *, system_instruction, messages, tools=None):
        return self._response

    def check_connection(self):
        return True, "OK"

    def get_provider_name(self):
        return "mock"

    def get_model_name(self):
        return "mock-model"


def test_mock_provider_response():
    provider = MockProvider(ProviderResponse(text="Bonjour Mohammed."))
    resp = provider.generate_response(system_instruction="sys", messages=[ChatMessage(role="user", content="hi")])
    assert resp.text == "Bonjour Mohammed."


def test_gemini_error_classification():
    assert isinstance(GeminiProvider._classify_error(RuntimeError("429 quota exceeded")), RateLimitError)
    assert isinstance(GeminiProvider._classify_error(RuntimeError("403 invalid api_key")), InvalidCredentialsError)
    assert isinstance(GeminiProvider._classify_error(RuntimeError("connection timeout")), ProviderUnavailableError)


def test_tool_authorization_and_validation(db_session, mohammed_ctx, other_patient_ctx):
    assert mohammed_ctx.patient_id is not None
    with pytest.raises(AuthorizationError):
        execute_validated_tool(
            db_session,
            other_patient_ctx,
            tool_name="get_followup_summary",
            arguments={},
            target_patient_id=mohammed_ctx.patient_id,
        )

    with pytest.raises(AuthorizationError):
        execute_validated_tool(
            db_session,
            mohammed_ctx,
            tool_name="drop_table_hack",
            arguments={},
            target_patient_id=mohammed_ctx.patient_id,
        )

    res = execute_validated_tool(
        db_session,
        mohammed_ctx,
        tool_name="request_healthcare_contact",
        arguments={"reason": "Besoin d'un appel"},
        target_patient_id=mohammed_ctx.patient_id,
    )
    assert "alert_id" in res
