import time
import uuid
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import func
from app.main import app
from app.core.database import SessionLocal
from app.core.redis import RedisCacheManager, cache_manager
from app.models.chat_session import ChatSession, ChatMessage
from app.models.request_log import RequestLog
from app.services.llm_service import llm_execution_service

client = TestClient(app)


def _register_user(prefix="hist"):
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@optiroute.ai"
    res = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "StrongPassword123!",
        "full_name": "Audit User"
    })
    assert res.status_code == 201
    data = res.json()
    return data["access_token"], data["user"]["id"], email


def test_conversation_history_persistence_tokens_and_isolation():
    token_a, user_a_id, email_a = _register_user("usera")
    token_b, _, _ = _register_user("userb")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 1. Create a conversation
    sess_res = client.post("/api/v1/chat/sessions", json={"title": "New Conversation"}, headers=headers_a)
    assert sess_res.status_code == 200
    session_id = sess_res.json()["session_id"]

    # 2. Send a prompt inside that conversation (mock provider response to avoid rate-limit flakiness)
    async def fake_gen(prompt, model_name, provider=None, **kwargs):
        return {
            "response_text": "Python variables store references to objects in memory.",
            "input_tokens": 25,
            "output_tokens": 45,
            "latency_ms": 110.0,
            "provider": provider or "cloudflare",
            "model": model_name,
            "is_mock": False,
        }

    with patch.object(llm_execution_service, "generate", side_effect=fake_gen):
        p_res = client.post("/api/v1/prompt/process", json={
            "prompt": f"Explain Python variables {uuid.uuid4().hex[:6]}",
            "session_id": session_id,
            "force_no_cache": True,
        }, headers=headers_a)
        assert p_res.status_code == 200
        p_data = p_res.json()
        assert p_data["input_tokens"] == 25
        assert p_data["output_tokens"] == 45
        assert p_data["total_tokens"] == 70
        assert p_data["benchmark_comparison"]["benchmarks_available"] is True

    # 3. Simulate page refresh & re-login: retrieve sessions & messages from DB
    login_res = client.post("/api/v1/auth/login", json={"email": email_a, "password": "StrongPassword123!"})
    assert login_res.status_code == 200
    fresh_headers_a = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    list_res = client.get("/api/v1/chat/sessions", headers=fresh_headers_a)
    assert list_res.status_code == 200
    sess_ids = [s["session_id"] for s in list_res.json()]
    assert session_id in sess_ids

    get_res = client.get(f"/api/v1/chat/sessions/{session_id}", headers=fresh_headers_a)
    assert get_res.status_code == 200
    sess_obj = get_res.json()
    assert sess_obj["title"] != "New Conversation"  # Auto-titled from first user message
    assert len(sess_obj["messages"]) == 2
    assistant_msg = sess_obj["messages"][1]
    assert assistant_msg["role"] == "assistant"
    assert assistant_msg["input_tokens"] == 25
    assert assistant_msg["output_tokens"] == 45
    assert assistant_msg["total_tokens"] == 70
    assert assistant_msg["provider"] is not None
    assert assistant_msg["cost_display"] is not None
    assert assistant_msg["benchmark_comparison"] is not None

    # 4. User B cannot access or delete User A's conversation
    assert client.get(f"/api/v1/chat/sessions/{session_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/v1/chat/sessions/{session_id}", headers=headers_b).status_code == 404

    # 5. User A deletes conversation
    del_res = client.delete(f"/api/v1/chat/sessions/{session_id}", headers=fresh_headers_a)
    assert del_res.status_code == 200
    assert client.get(f"/api/v1/chat/sessions/{session_id}", headers=fresh_headers_a).status_code == 404


@pytest.mark.asyncio
async def test_redis_cache_miss_hit_ttl_and_fallback():
    rcm = RedisCacheManager()
    await rcm.init()
    key = f"optiroute:cache:audit_{uuid.uuid4().hex[:8]}"
    assert await rcm.get(key) is None  # MISS
    await rcm.set(key, '{"response":"ok"}', ttl=1)
    assert await rcm.get(key) == '{"response":"ok"}'  # HIT
    time.sleep(1.25)
    assert await rcm.get(key) is None  # Expired

    # Redis unavailable -> in-memory fallback
    with patch.object(rcm, "_ensure_redis", return_value=False):
        await rcm.set(key, '{"response":"mem"}', ttl=10)
        assert await rcm.get(key) == '{"response":"mem"}'


def test_analytics_consistency_with_sqlite_records():
    db = SessionLocal()
    ov = client.get("/api/v1/analytics/overview").json()
    totals = ov["paid_benchmark_comparison"]["totals"]
    db_req_count = db.query(func.count(RequestLog.id)).scalar()
    db_in_tok = int(db.query(func.sum(RequestLog.input_tokens)).filter(RequestLog.cache_hit == False).scalar() or 0)
    db_out_tok = int(db.query(func.sum(RequestLog.output_tokens)).filter(RequestLog.cache_hit == False).scalar() or 0)
    assert ov["overview"]["total_requests"] == db_req_count
    assert totals["total_input_tokens"] == db_in_tok
    assert totals["total_output_tokens"] == db_out_tok
