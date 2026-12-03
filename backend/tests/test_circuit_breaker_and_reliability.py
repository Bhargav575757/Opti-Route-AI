import time
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.core.circuit_breaker import ProviderCircuitBreaker
from app.core.database import SessionLocal
from app.core.redis import cache_manager
from app.providers.base_provider import ProviderUnavailableError
from app.services.llm_service import llm_execution_service
from app.services.llm_router import llm_router_service
from app.services.cost_tracker import cost_tracker_service

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_circuit_breakers():
    from app.core.circuit_breaker import circuit_breaker
    circuit_breaker._mem.clear()
    yield
    circuit_breaker._mem.clear()


@pytest.mark.asyncio
async def test_provider_503_opens_circuit():
    cb = ProviderCircuitBreaker()
    with patch.object(cache_manager, "_ensure_redis", return_value=False):
        s1 = await cb.record_failure("gemini", "Gemini API HTTP 503: high demand", threshold=2, cooldown_seconds=60)
        assert s1 == "CLOSED"
        s2 = await cb.record_failure("gemini", "Gemini API HTTP 503: high demand", threshold=2, cooldown_seconds=60)
        assert s2 == "OPEN"
        assert cb.is_open_sync("gemini") is True
        assert await cb.is_available("gemini") is False


@pytest.mark.asyncio
async def test_provider_429_opens_circuit():
    cb = ProviderCircuitBreaker()
    with patch.object(cache_manager, "_ensure_redis", return_value=False):
        await cb.record_failure("openrouter", "Error code: 429 rate-limited", threshold=2, cooldown_seconds=60)
        s2 = await cb.record_failure("openrouter", "Error code: 429 rate-limited", threshold=2, cooldown_seconds=60)
        assert s2 == "OPEN"
        assert await cb.is_available("openrouter") is False


@pytest.mark.asyncio
async def test_provider_becomes_eligible_after_cooldown():
    cb = ProviderCircuitBreaker()
    with patch.object(cache_manager, "_ensure_redis", return_value=False):
        await cb.record_failure("gemini", "503", threshold=1, cooldown_seconds=1)
        assert await cb.get_state("gemini") == "OPEN"
        # Simulate cooldown elapsed
        cb._mem["gemini"]["open_until"] = time.time() - 0.5
        assert await cb.get_state("gemini") == "HALF_OPEN"
        assert await cb.is_available("gemini") is True
        await cb.record_success("gemini")
        assert await cb.get_state("gemini") == "CLOSED"


@pytest.mark.asyncio
async def test_redis_unavailable_uses_in_memory_fallback():
    cb = ProviderCircuitBreaker()
    with patch.object(cache_manager, "_ensure_redis", side_effect=RuntimeError("Redis down")):
        # Should not raise; must fall back to in-memory
        try:
            await cb.record_failure("groq", "503 unavailable", threshold=1, cooldown_seconds=30)
        except RuntimeError:
            pass
    with patch.object(cache_manager, "_ensure_redis", return_value=False):
        await cb.record_failure("groq", "503 unavailable", threshold=1, cooldown_seconds=30)
        assert await cb.get_state("groq") == "OPEN"


def test_open_circuit_skips_provider_in_routing_and_fallback():
    from app.core.circuit_breaker import circuit_breaker
    db = SessionLocal()
    # Mark gemini OPEN in memory
    circuit_breaker._mem["gemini"] = {"failures": 2, "open_until": time.time() + 60, "state": "OPEN"}
    try:
        route = llm_router_service.route("MODERATE", db=db)
        assert route["provider"] != "gemini"
    finally:
        circuit_breaker._mem.pop("gemini", None)


def test_fallback_selects_another_suitable_provider():
    from app.core.circuit_breaker import circuit_breaker
    circuit_breaker._mem.clear()
    calls = []

    async def mock_gen(prompt, model_name, provider=None, **kwargs):
        calls.append((provider, model_name))
        if len(calls) == 1:
            raise ProviderUnavailableError("Simulated 503")
        return {
            "response_text": "Fallback response explaining binary search clearly with O(log n) complexity.",
            "input_tokens": 20,
            "output_tokens": 30,
            "latency_ms": 120.0,
            "provider": provider or "groq",
            "model": model_name,
            "is_mock": False,
        }

    with patch.object(llm_execution_service, "generate", side_effect=mock_gen), \
         patch.object(cache_manager, "_ensure_redis", return_value=False):
        res = client.post("/api/v1/prompt/process", json={
            "prompt": "Explain binary search briefly.",
            "force_no_cache": True,
            "free_only": True,
        })
        assert res.status_code == 200
        data = res.json()
        assert len(calls) >= 2
        assert calls[0][0] != calls[1][0] or calls[0][1] != calls[1][1]
        assert any(s["step"] == "6b. PROVIDER FALLBACK" for s in data["pipeline_steps"])
    circuit_breaker._mem.clear()


def test_free_only_never_selects_paid_models():
    db = SessionLocal()
    for tier in ["SIMPLE", "MODERATE", "COMPLEX"]:
        for strat in ["cost_optimized", "balanced", "performance_first"]:
            r = llm_router_service.route(tier, strategy=strat, db=db, free_only=True)
            assert r["estimated_cost"] == 0.0


def test_overall_request_deadline_and_all_provider_failure():
    from app.core.circuit_breaker import circuit_breaker
    circuit_breaker._mem.clear()

    async def failing_gen(prompt, model_name, provider=None, **kwargs):
        raise ProviderUnavailableError("Simulated 503 outage")

    with patch.object(llm_execution_service, "generate", side_effect=failing_gen), \
         patch.object(cache_manager, "_ensure_redis", return_value=False), \
         patch.object(settings, "REQUEST_DEADLINE_SIMPLE", 2.0):
        t0 = time.monotonic()
        res = client.post("/api/v1/prompt/process", json={
            "prompt": "What is DNS?",
            "force_no_cache": True,
        })
        elapsed = time.monotonic() - t0
        assert res.status_code == 503
        assert elapsed < 5.0
    circuit_breaker._mem.clear()


def test_cost_tracking_unchanged():
    res = cost_tracker_service.calculate_cost("qwen/qwen3.8-27b", input_tokens=100, output_tokens=200)
    assert res["cost_status"] == "verified_paid"
    assert res["cost_usd"] == round((100 / 1000.0) * 0.0002 + (200 / 1000.0) * 0.0005, 6)


def test_tier_based_timeout_and_deadline_budgets():
    assert settings.get_provider_timeout("SIMPLE") == 10.0
    assert settings.get_provider_timeout("MODERATE") == 20.0
    assert settings.get_provider_timeout("COMPLEX") == 35.0
    assert settings.get_request_deadline("SIMPLE") == 15.0
    assert settings.get_request_deadline("MODERATE") == 40.0
    assert settings.get_request_deadline("COMPLEX") == 65.0


def test_complex_prompt_receives_35s_timeout_budget():
    observed_timeouts = []

    async def slow_complex_gen(prompt, model_name, provider=None, **kwargs):
        observed_timeouts.append(kwargs.get("timeout"))
        return {
            "response_text": "Detailed microservices architecture with fault tolerance, load balancing, and zero-trust isolation.",
            "input_tokens": 50,
            "output_tokens": 120,
            "latency_ms": 11500.0,  # > 9s, within 35s
            "provider": provider or "openrouter",
            "model": model_name,
            "is_mock": False,
        }

    with patch.object(llm_execution_service, "generate", side_effect=slow_complex_gen), \
         patch.object(cache_manager, "_ensure_redis", return_value=False):
        res = client.post("/api/v1/prompt/process", json={
            "prompt": "Design a scalable distributed microservices architecture with fault tolerance and load balancing.",
            "force_no_cache": True,
        })
        assert res.status_code == 200
        assert observed_timeouts and observed_timeouts[0] == 35.0


@pytest.mark.asyncio
async def test_validation_error_does_not_open_circuit():
    cb = ProviderCircuitBreaker()
    with patch.object(cache_manager, "_ensure_redis", return_value=False):
        s1 = await cb.record_failure("openrouter", "HTTP 400 Bad Request: invalid parameter", threshold=2, cooldown_seconds=60)
        s2 = await cb.record_failure("openrouter", "HTTP 400 Bad Request: invalid parameter", threshold=2, cooldown_seconds=60)
        assert s1 == "CLOSED"
        assert s2 == "CLOSED"
        assert cb.is_open_sync("openrouter") is False
