import pytest
from app.providers.mock_provider import MockLLMProvider
from app.providers.openai_provider import OpenAIProvider
from app.providers.groq_provider import GroqProvider
from app.providers.ollama_provider import OllamaProvider
from app.services.llm_service import llm_execution_service

@pytest.mark.asyncio
async def test_mock_provider_structure():
    mock = MockLLMProvider()
    res = await mock.generate_response("Write a python function to add two numbers.", "mock-fast", simulated_delay=0.0)
    assert res["is_mock"] is True
    assert res["provider"] == "mock"
    assert "response_text" in res
    assert res["input_tokens"] > 0
    assert res["output_tokens"] > 0

@pytest.mark.asyncio
async def test_provider_health_checks():
    health = await llm_execution_service.check_all_providers()
    assert "openai" in health
    assert "groq" in health
    assert "ollama" in health
    assert "mock" in health
    assert health["mock"]["status"] == "healthy"

@pytest.mark.asyncio
async def test_mock_fallback_transparency(monkeypatch):
    from app.core.config import settings
    # An unconfigured OpenAI provider with fallback explicitly enabled must disclose fallback
    monkeypatch.setattr(settings, "ALLOW_MOCK_FALLBACK", True)
    openai = OpenAIProvider()
    res = await openai.generate_response("Test prompt", "gpt-3.5-turbo", simulated_delay=0.0)
    assert res["is_mock"] is True
    assert "fallback" in res["provider"] or res.get("is_fallback") is True

