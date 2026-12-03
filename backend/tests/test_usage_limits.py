import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, Base, engine
from app.models.request_log import RequestLog
from app.models.user import User


def _register(client: TestClient, prefix: str):
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
    pwd = "StrongPassword123!"
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": pwd,
            "confirm_password": pwd,
            "full_name": "Usage Tester",
        },
    )
    assert res.status_code in (200, 201), res.text
    data = res.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]["id"]


def test_usage_aggregations_timezone_cache_unknown_and_isolation():
    Base.metadata.create_all(bind=engine)
    client = TestClient(app)
    headers_a, user_a_id = _register(client, "usage_a")
    headers_b, user_b_id = _register(client, "usage_b")

    db = SessionLocal()
    try:
        # 1) UTC 2026-05-01 19:00:00 == IST 2026-05-02 00:30:00 (timezone boundary check!)
        l1 = RequestLog(
            request_id=f"req-tz-{uuid.uuid4().hex[:8]}",
            user_id=user_a_id,
            prompt="Boundary prompt IST May 2",
            response="Answer 1",
            complexity="SIMPLE",
            initial_model="openai/gpt-oss-20b",
            selected_model="openai/gpt-oss-20b",
            actual_provider="groq",
            cache_hit=False,
            input_tokens=100,
            output_tokens=200,
            total_tokens=300,
            cost_inr=2.5,
            actual_cost_status="verified_paid",
            benchmark_details={"primary_benchmark": {"equivalent_cost_inr": 10.0}},
            quality_status="PASS",
            created_at=datetime(2026, 5, 1, 19, 0, 0, tzinfo=timezone.utc),
        )
        # 2) Cache hit on same IST day (2026-05-02 01:00 IST): counts as request, 0 new tokens
        l2 = RequestLog(
            request_id=f"req-cache-{uuid.uuid4().hex[:8]}",
            user_id=user_a_id,
            prompt="Cached prompt IST May 2",
            response="Cached answer",
            complexity="SIMPLE",
            initial_model="openai/gpt-oss-20b",
            selected_model="openai/gpt-oss-20b",
            actual_provider="cache",
            cache_hit=True,
            input_tokens=0,
            output_tokens=0,
            total_tokens=0,
            cost_inr=0.0,
            actual_cost_status="verified_free",
            quality_status="PASS",
            created_at=datetime(2026, 5, 1, 19, 30, 0, tzinfo=timezone.utc),
        )
        # 3) Unknown cost request on 2026-05-03 IST
        l3 = RequestLog(
            request_id=f"req-unk-{uuid.uuid4().hex[:8]}",
            user_id=user_a_id,
            prompt="Unknown cost prompt",
            response="Answer 3",
            complexity="MODERATE",
            initial_model="unknown-model",
            selected_model="unknown-model",
            actual_provider="openrouter",
            cache_hit=False,
            input_tokens=50,
            output_tokens=50,
            total_tokens=100,
            cost_inr=0.0,
            actual_cost_status="pricing_unavailable",
            quality_status="PASS",
            created_at=datetime(2026, 5, 3, 6, 0, 0, tzinfo=timezone.utc),
        )
        # 4) Failed request on 2026-05-03 IST (must not fabricate tokens/costs)
        l4 = RequestLog(
            request_id=f"req-fail-{uuid.uuid4().hex[:8]}",
            user_id=user_a_id,
            prompt="Failed prompt",
            response="",
            complexity="COMPLEX",
            initial_model="gemma-4-26b-a4b-it",
            selected_model="gemma-4-26b-a4b-it",
            actual_provider="gemini",
            cache_hit=False,
            input_tokens=0,
            output_tokens=0,
            total_tokens=0,
            cost_inr=0.0,
            actual_cost_status="failed",
            quality_status="FAIL",
            created_at=datetime(2026, 5, 3, 7, 0, 0, tzinfo=timezone.utc),
        )
        # 5) User B's record (must never appear for User A)
        lb = RequestLog(
            request_id=f"req-b-{uuid.uuid4().hex[:8]}",
            user_id=user_b_id,
            prompt="User B secret prompt",
            response="Secret",
            complexity="SIMPLE",
            initial_model="openai/gpt-oss-20b",
            selected_model="openai/gpt-oss-20b",
            actual_provider="groq",
            cache_hit=False,
            input_tokens=999,
            output_tokens=999,
            total_tokens=1998,
            cost_inr=50.0,
            actual_cost_status="verified_paid",
            quality_status="PASS",
            created_at=datetime(2026, 5, 2, 5, 0, 0, tzinfo=timezone.utc),
        )
        db.add_all([l1, l2, l3, l4, lb])
        db.commit()
    finally:
        db.close()

    # Daily view for 2026-05-02 IST -> must include l1 + l2 (NOT 2026-05-01!)
    d_may1 = client.get("/api/v1/usage/summary?view=daily&date=2026-05-01", headers=headers_a).json()
    assert d_may1["overview"]["total_requests"] == 0

    d_may2 = client.get("/api/v1/usage/summary?view=daily&date=2026-05-02", headers=headers_a).json()
    assert d_may2["timezone"] == "Asia/Kolkata"
    assert d_may2["overview"]["total_requests"] == 2
    assert d_may2["overview"]["cache_hits"] == 1
    assert d_may2["overview"]["total_tokens"] == 300
    assert d_may2["overview"]["actual_cost_inr"] == 2.5
    assert d_may2["overview"]["benchmark_cost_inr"] == 10.0
    assert d_may2["overview"]["estimated_savings_inr"] == 7.5
    assert len(d_may2["period"]["daily_prompts"]) == 2

    # Monthly view for 2026-05 -> all 4 User A records (300 + 100 = 400 tokens, 1 unknown cost, 1 failed)
    m_may = client.get("/api/v1/usage/summary?view=monthly&month=2026-05", headers=headers_a).json()
    assert m_may["overview"]["total_requests"] == 4
    assert m_may["overview"]["total_tokens"] == 400
    assert m_may["overview"]["unknown_cost_requests"] == 2  # l3 pricing_unavailable + l4 failed
    assert m_may["overview"]["failed_requests"] == 1
    assert m_may["period"]["highlight"]["highest_usage_label"] == "2"

    # Yearly view for 2026
    y_2026 = client.get("/api/v1/usage/summary?view=yearly&year=2026&sort_by=most_requests", headers=headers_a).json()
    assert y_2026["overview"]["total_requests"] == 4
    assert y_2026["period"]["highlight"]["highest_usage_label"] == "May"
    assert len(y_2026["models"]) >= 3

    # History search & filters + unknown/failed representation
    hist = client.get("/api/v1/usage/history?status=failed", headers=headers_a).json()
    assert hist["total"] == 1
    assert hist["items"][0]["total_tokens"] is None
    assert hist["items"][0]["actual_cost_inr"] is None

    # User isolation: User B only sees User B's 1998 tokens
    b_may = client.get("/api/v1/usage/summary?view=monthly&month=2026-05", headers=headers_b).json()
    assert b_may["overview"]["total_requests"] == 1
    assert b_may["overview"]["total_tokens"] == 1998


def test_budget_limits_alerts_and_block_vs_warn():
    Base.metadata.create_all(bind=engine)
    client = TestClient(app)
    headers, user_id = _register(client, "usage_budget")

    # Configure daily limit = ₹10.00, action = warn
    upd = client.put(
        "/api/v1/usage/limits",
        json={
            "daily_limit_inr": 10.0,
            "monthly_limit_inr": 100.0,
            "yearly_limit_inr": 1000.0,
            "exhaustion_action": "warn",
        },
        headers=headers,
    )
    assert upd.status_code == 200

    # Insert today's spend = ₹8.00 (80% -> triggers 75% alert, remaining = ₹2.00)
    db = SessionLocal()
    try:
        db.add(
            RequestLog(
                request_id=f"req-bud-{uuid.uuid4().hex[:8]}",
                user_id=user_id,
                prompt="Budget test prompt",
                response="Ok",
                complexity="SIMPLE",
                initial_model="openai/gpt-oss-20b",
                selected_model="openai/gpt-oss-20b",
                actual_provider="groq",
                cache_hit=False,
                input_tokens=100,
                output_tokens=100,
                total_tokens=200,
                cost_inr=8.0,
                actual_cost_status="verified_paid",
                quality_status="PASS",
                created_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
    finally:
        db.close()

    summ = client.get("/api/v1/usage/summary?view=daily", headers=headers).json()
    assert summ["budget"]["daily"]["consumed_inr"] == 8.0
    assert summ["budget"]["daily"]["remaining_inr"] == 2.0
    assert summ["budget"]["daily"]["percentage_used"] == 80.0
    assert any(a["period"] == "daily" and a["threshold_pct"] == 75 for a in summ["budget"]["alerts"])

    # Exhaust daily budget (add ₹3.00 -> ₹11.00 / ₹10.00 = 110%)
    db = SessionLocal()
    try:
        db.add(
            RequestLog(
                request_id=f"req-bud2-{uuid.uuid4().hex[:8]}",
                user_id=user_id,
                prompt="Budget exhaust prompt",
                response="Ok",
                complexity="SIMPLE",
                initial_model="openai/gpt-oss-20b",
                selected_model="openai/gpt-oss-20b",
                actual_provider="groq",
                cache_hit=False,
                input_tokens=50,
                output_tokens=50,
                total_tokens=100,
                cost_inr=3.0,
                actual_cost_status="verified_paid",
                quality_status="PASS",
                created_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
    finally:
        db.close()

    # With exhaustion_action='warn', request is still allowed (with BUDGET WARNING step)
    mock_gen = AsyncMock(
        return_value={
            "response_text": "Allowed with warning response.",
            "model": "openai/gpt-oss-20b",
            "provider": "groq",
            "input_tokens": 10,
            "output_tokens": 10,
            "latency_ms": 50.0,
            "is_mock": False,
        }
    )
    with patch("app.services.llm_service.llm_execution_service.generate", mock_gen), \
         patch("app.core.circuit_breaker.circuit_breaker.get_state", AsyncMock(return_value="CLOSED")):
        ok_res = client.post(
            "/api/v1/prompt/process",
            json={"prompt": "Hello after budget exhausted", "force_no_cache": True},
            headers=headers,
        )
        assert ok_res.status_code == 200
        assert any(s["step"] == "1b. BUDGET WARNING" for s in ok_res.json()["pipeline_steps"])

    # Switch to exhaustion_action='block' -> next request must return 429
    client.put(
        "/api/v1/usage/limits",
        json={
            "daily_limit_inr": 10.0,
            "monthly_limit_inr": 100.0,
            "yearly_limit_inr": 1000.0,
            "exhaustion_action": "block",
        },
        headers=headers,
    )
    blk_res = client.post(
        "/api/v1/prompt/process",
        json={"prompt": "Should be blocked", "force_no_cache": True},
        headers=headers,
    )
    assert blk_res.status_code == 429
