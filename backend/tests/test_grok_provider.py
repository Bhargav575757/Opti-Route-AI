from unittest.mock import AsyncMock, MagicMock, patch
import httpx
import pytest

from app.core.config import settings
from app.providers.base_provider import ProviderAuthError, ProviderTimeoutError, ProviderUnavailableError
from app.providers.grok_provider import GrokProvider, XAI_BASE_URL
from app.services.cost_tracker import cost_tracker_service
from app.services.llm_router import llm_router_service
from app.services.llm_service import llm_execution_service


def test_xai_and_grok_env_keys_and_routing_resolution(monkeypatch):
    monkeypatch.setattr(settings, "XAI_API_KEY", "xai-test-key-123456", raising=False)
    monkeypatch.setattr(settings, "GROK_API_KEY", None, raising=False)
    assert settings.xai_api_key == "xai-test-key-123456"
    assert llm_router_service._is_provider_available("grok") is True
    assert llm_execution_service._resolve_provider_key("grok-3-mini") == "grok"
    assert llm_execution_service._resolve_provider_key("grok-3") == "grok"

    monkeypatch.setattr(settings, "XAI_API_KEY", None, raising=False)
    monkeypatch.setattr(settings, "GROK_API_KEY", "grok-fallback-key-123456", raising=False)
    assert settings.xai_api_key == "grok-fallback-key-123456"
    assert llm_router_service._is_provider_available("grok") is True


@pytest.mark.asyncio
async def test_grok_provider_generate_and_cost_tracking(monkeypatch):
    monkeypatch.setattr(settings, "XAI_API_KEY", "xai-test-key-123456", raising=False)
    provider = GrokProvider()
    assert provider.is_configured is True

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "model": "grok-3-mini",
        "choices": [{"message": {"content": "Hello from xAI Grok!"}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 8},
    }

    mock_client = AsyncMock()
    mock_client.post.return_value = mock_resp
    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = mock_client

    with patch("app.providers.grok_provider.httpx.AsyncClient", return_value=mock_cm):
        res = await provider.generate_response("Say hi", "grok-3-mini")

    assert res["provider"] == "grok"
    assert res["model"] == "grok-3-mini"
    assert res["response_text"] == "Hello from xAI Grok!"
    assert res["input_tokens"] == 12
    assert res["output_tokens"] == 8
    assert res["is_mock"] is False

    called_url = mock_client.post.call_args[0][0]
    assert called_url == f"{XAI_BASE_URL}/chat/completions"

    cost = cost_tracker_service.calculate_cost("grok-3-mini", 1000, 1000)
    assert cost["cost_status"] == "verified_paid"
    assert cost["cost_inr"] > 0


@pytest.mark.asyncio
async def test_grok_provider_error_handling_and_health_check(monkeypatch):
    monkeypatch.setattr(settings, "XAI_API_KEY", "xai-test-key-123456", raising=False)
    provider = GrokProvider()

    # 401 -> ProviderAuthError
    resp_401 = MagicMock(status_code=401, text="Invalid API key")
    c401 = AsyncMock()
    c401.post.return_value = resp_401
    cm401 = AsyncMock()
    cm401.__aenter__.return_value = c401
    with patch("app.providers.grok_provider.httpx.AsyncClient", return_value=cm401):
        with pytest.raises(ProviderAuthError):
            await provider.generate_response("Hi", "grok-3")

    # 400 Incorrect API key -> ProviderAuthError (xAI returns 400 for invalid keys)
    resp_400 = MagicMock(status_code=400, text='{"code":"invalid-argument","error":"Incorrect API key provided."}')
    c400 = AsyncMock()
    c400.post.return_value = resp_400
    cm400 = AsyncMock()
    cm400.__aenter__.return_value = c400
    with patch("app.providers.grok_provider.httpx.AsyncClient", return_value=cm400):
        with pytest.raises(ProviderAuthError):
            await provider.generate_response("Hi", "grok-3")

    # Health check 400 Incorrect API key -> auth_error (not unreachable)
    c400_hc = AsyncMock()
    c400_hc.get.return_value = resp_400
    cm400_hc = AsyncMock()
    cm400_hc.__aenter__.return_value = c400_hc
    with patch("app.providers.grok_provider.httpx.AsyncClient", return_value=cm400_hc):
        hc_bad = await provider.health_check()
    assert hc_bad["status"] == "auth_error"
    assert hc_bad["available"] is False

    # 429 -> ProviderUnavailableError
    resp_429 = MagicMock(status_code=429, text="Rate limited")
    c429 = AsyncMock()
    c429.post.return_value = resp_429
    cm429 = AsyncMock()
    cm429.__aenter__.return_value = c429
    with patch("app.providers.grok_provider.httpx.AsyncClient", return_value=cm429):
        with pytest.raises(ProviderUnavailableError):
            await provider.generate_response("Hi", "grok-3")

    # Timeout -> ProviderTimeoutError
    c_to = AsyncMock()
    c_to.post.side_effect = httpx.ReadTimeout("Timed out")
    cm_to = AsyncMock()
    cm_to.__aenter__.return_value = c_to
    with patch("app.providers.grok_provider.httpx.AsyncClient", return_value=cm_to):
        with pytest.raises(ProviderTimeoutError):
            await provider.generate_response("Hi", "grok-3")

    # Health check 200 -> healthy & no key leaked
    resp_hc = MagicMock(status_code=200)
    resp_hc.json.return_value = {"data": [{"id": "grok-3-mini"}, {"id": "grok-3"}]}
    c_hc = AsyncMock()
    c_hc.get.return_value = resp_hc
    cm_hc = AsyncMock()
    cm_hc.__aenter__.return_value = c_hc
    with patch("app.providers.grok_provider.httpx.AsyncClient", return_value=cm_hc):
        hc = await provider.health_check()
    assert hc["provider"] == "grok"
    assert hc["status"] == "healthy"
    assert hc["available"] is True
    assert hc["model_count"] == 2
    assert "configured_key" not in hc
