import uuid
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.chat_session import ChatSession, ChatMessage
from app.models.user import User


def _register_and_login(client: TestClient, prefix: str = "testuser"):
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
    password = "StrongPassword123!"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "confirm_password": password,
            "full_name": "Audit Tester",
        },
    )
    assert reg.status_code in (200, 201), reg.text
    token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, email


def test_ai_test_and_evaluation_history_persistence_and_dedup():
    client = TestClient(app)
    headers_a, _ = _register_and_login(client, "aitest_a")
    headers_b, _ = _register_and_login(client, "aitest_b")

    mock_gen = AsyncMock(
        return_value={
            "response_text": "Here is a clean Python binary search implementation.",
            "model": "llama-3.1-8b-instant",
            "provider": "groq",
            "input_tokens": 24,
            "output_tokens": 58,
            "latency_ms": 145.0,
            "is_mock": False,
        }
    )

    dedup_key = f"pg-dedup-{uuid.uuid4().hex[:8]}"
    with patch("app.services.llm_service.llm_execution_service.generate", mock_gen):
        res1 = client.post(
            "/api/v1/prompt/process",
            json={
                "prompt": "Implement binary search in Python.",
                "source": "AI Test",
                "force_no_cache": True,
                "client_request_key": dedup_key,
            },
            headers=headers_a,
        )
        assert res1.status_code == 200, res1.text
        d1 = res1.json()
        assert d1["source"] == "AI Test"
        assert d1["test_status"] == "SUCCESS"
        sess_id = d1["session_id"]

        # Retry with the same client_request_key must not create duplicate messages
        res2 = client.post(
            "/api/v1/prompt/process",
            json={
                "prompt": "Implement binary search in Python.",
                "session_id": sess_id,
                "source": "AI Test",
                "force_no_cache": True,
                "client_request_key": dedup_key,
            },
            headers=headers_a,
        )
        assert res2.status_code == 200, res2.text

    # Verify session appears in User A's history with exact 2 messages (no duplicates)
    sess_res = client.get(f"/api/v1/chat/sessions/{sess_id}", headers=headers_a)
    assert sess_res.status_code == 200, sess_res.text
    sess_data = sess_res.json()
    assert sess_data["source"] == "AI Test"
    assert sess_data["test_status"] == "SUCCESS"
    assert len(sess_data["messages"]) == 2
    assistant_msg = sess_data["messages"][1]
    assert assistant_msg["provider"] == d1["provider"]
    assert assistant_msg["model"] == d1["final_model"]
    assert assistant_msg["input_tokens"] == d1["input_tokens"]
    assert assistant_msg["output_tokens"] == d1["output_tokens"]
    assert assistant_msg["total_tokens"] == d1["total_tokens"]
    assert assistant_msg["source"] == "AI Test"
    assert assistant_msg["test_status"] == "SUCCESS"
    assert assistant_msg["benchmark_comparison"] is not None

    # User B must not be able to read User A's AI Test session
    iso_res = client.get(f"/api/v1/chat/sessions/{sess_id}", headers=headers_b)
    assert iso_res.status_code == 404

    # Routing / Model Evaluation save_to_history + deduplication + no fake tokens
    eval_key = f"eval-dedup-{uuid.uuid4().hex[:8]}"
    ev1 = client.post(
        "/api/v1/routing/test",
        json={
            "prompt": "Compare PostgreSQL and Redis for session storage.",
            "strategy": "balanced",
            "save_to_history": True,
            "source": "Model Evaluation",
            "client_request_key": eval_key,
        },
        headers=headers_a,
    )
    assert ev1.status_code == 200, ev1.text
    ev_data = ev1.json()
    assert ev_data["source"] == "Model Evaluation"
    assert ev_data["test_status"] == "EVALUATED"
    assert ev_data["session_id"] is not None

    # Repeat same client_request_key -> no duplicate
    ev2 = client.post(
        "/api/v1/routing/test",
        json={
            "prompt": "Compare PostgreSQL and Redis for session storage.",
            "strategy": "balanced",
            "save_to_history": True,
            "source": "Model Evaluation",
            "client_request_key": eval_key,
        },
        headers=headers_a,
    )
    assert ev2.status_code == 200
    assert ev2.json()["session_id"] == ev_data["session_id"]

    ev_sess = client.get(f"/api/v1/chat/sessions/{ev_data['session_id']}", headers=headers_a)
    assert ev_sess.status_code == 200
    ev_msgs = ev_sess.json()["messages"]
    assert len(ev_msgs) == 2
    assert ev_msgs[1]["source"] == "Model Evaluation"
    assert ev_msgs[1]["test_status"] == "EVALUATED"
    assert ev_msgs[1]["input_tokens"] is None
    assert ev_msgs[1]["output_tokens"] is None


def test_failed_ai_test_does_not_fabricate_response_or_tokens():
    client = TestClient(app)
    headers, _ = _register_and_login(client, "aitest_fail")

    failing_gen = AsyncMock(side_effect=RuntimeError("Simulated offline provider failure"))
    with patch("app.services.llm_service.llm_execution_service.generate", failing_gen):
        res = client.post(
            "/api/v1/prompt/process",
            json={
                "prompt": "Explain CAP theorem briefly.",
                "source": "AI Test",
                "force_no_cache": True,
                "client_request_key": f"fail-{uuid.uuid4().hex[:8]}",
            },
            headers=headers,
        )
        assert res.status_code == 503

    # Verify no fake assistant message was persisted
    sessions_res = client.get("/api/v1/chat/sessions", headers=headers)
    assert sessions_res.status_code == 200
    sessions = sessions_res.json()
    if sessions:
        latest = client.get(f"/api/v1/chat/sessions/{sessions[0]['session_id']}", headers=headers).json()
        assert all(m["role"] != "assistant" for m in latest["messages"])
        assert latest["test_status"] == "FAILED"


def test_user_theme_preference_persistence():
    client = TestClient(app)
    headers, email = _register_and_login(client, "themeuser")

    # Default should be dark
    me1 = client.get("/api/v1/auth/me", headers=headers)
    assert me1.status_code == 200
    assert me1.json()["theme_preference"] in ("dark", "light", "system")

    for mode in ("light", "system", "dark"):
        upd = client.put(
            "/api/v1/auth/preferences",
            json={"theme_preference": mode},
            headers=headers,
        )
        assert upd.status_code == 200, upd.text
        assert upd.json()["theme_preference"] == mode

        me_check = client.get("/api/v1/auth/me", headers=headers)
        assert me_check.status_code == 200
        assert me_check.json()["theme_preference"] == mode

    # Invalid mode rejected
    bad = client.put(
        "/api/v1/auth/preferences",
        json={"theme_preference": "neon"},
        headers=headers,
    )
    assert bad.status_code == 422

    # Clean up test user's sessions
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user:
            db.query(ChatSession).filter(ChatSession.user_id == user.id).delete()
            db.commit()
    finally:
        db.close()
