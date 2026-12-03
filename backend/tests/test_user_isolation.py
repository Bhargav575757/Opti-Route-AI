import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_chat_session_user_isolation():
    # Register User A
    user_a_email = f"alice_{uuid.uuid4().hex[:8]}@optiroute.ai"
    res_a = client.post("/api/v1/auth/register", json={
        "email": user_a_email, "password": "PasswordAlice123!", "full_name": "Alice"
    })
    assert res_a.status_code == 201
    token_a = res_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Register User B
    user_b_email = f"bob_{uuid.uuid4().hex[:8]}@optiroute.ai"
    res_b = client.post("/api/v1/auth/register", json={
        "email": user_b_email, "password": "PasswordBob123!", "full_name": "Bob"
    })
    assert res_b.status_code == 201
    token_b = res_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Alice creates a chat session
    sess_res = client.post("/api/v1/chat/sessions", json={"title": "Alice Secret Project"}, headers=headers_a)
    assert sess_res.status_code == 200
    alice_session_id = sess_res.json()["session_id"]

    # Bob lists sessions -> Alice's session must NOT appear
    bob_list = client.get("/api/v1/chat/sessions", headers=headers_b)
    assert bob_list.status_code == 200
    bob_sessions = [s["session_id"] for s in bob_list.json()]
    assert alice_session_id not in bob_sessions

    # Bob attempts to get Alice's session directly -> 404/Access Denied
    bob_get = client.get(f"/api/v1/chat/sessions/{alice_session_id}", headers=headers_b)
    assert bob_get.status_code == 404

    # Bob attempts to delete Alice's session -> 404/Access Denied
    bob_del = client.delete(f"/api/v1/chat/sessions/{alice_session_id}", headers=headers_b)
    assert bob_del.status_code == 404

    # Alice gets her own session -> 200 OK
    alice_get = client.get(f"/api/v1/chat/sessions/{alice_session_id}", headers=headers_a)
    assert alice_get.status_code == 200
    assert alice_get.json()["session_id"] == alice_session_id

def test_subscription_upgrade_user_isolation():
    # Register Charlie and Dave
    res_c = client.post("/api/v1/auth/register", json={
        "email": f"charlie_{uuid.uuid4().hex[:8]}@optiroute.ai", "password": "Password123!", "full_name": "Charlie"
    })
    assert res_c.status_code == 201
    token_c = res_c.json()["access_token"]
    headers_c = {"Authorization": f"Bearer {token_c}"}

    res_d = client.post("/api/v1/auth/register", json={
        "email": f"dave_{uuid.uuid4().hex[:8]}@optiroute.ai", "password": "Password123!", "full_name": "Dave"
    })
    assert res_d.status_code == 201
    token_d = res_d.json()["access_token"]
    headers_d = {"Authorization": f"Bearer {token_d}"}

    # Unauthenticated upgrade must fail with 401
    unauth_res = client.post("/api/v1/subscription/upgrade", json={"plan_tier": "pro"})
    assert unauth_res.status_code == 401

    # Charlie upgrades to "pro"
    up_res = client.post("/api/v1/subscription/upgrade", json={"plan_tier": "pro"}, headers=headers_c)
    assert up_res.status_code == 200
    assert up_res.json()["plan_tier"] == "pro"

    # Verify Charlie is now "pro"
    me_c = client.get("/api/v1/auth/me", headers=headers_c).json()
    assert me_c["plan_tier"] == "pro"

    # Verify Dave is still "free" (No cross-user contamination)
    me_d = client.get("/api/v1/auth/me", headers=headers_d).json()
    assert me_d["plan_tier"] == "free"

def test_authenticated_prompt_links_user_session():
    res = client.post("/api/v1/auth/register", json={
        "email": f"eva_{uuid.uuid4().hex[:8]}@optiroute.ai", "password": "Password123!", "full_name": "Eva"
    })
    assert res.status_code == 201
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Process prompt as authenticated user
    prompt_res = client.post("/api/v1/prompt/process", json={
        "prompt": f"Explain quantum computing briefly {uuid.uuid4().hex[:6]}.",
        "force_no_cache": True
    }, headers=headers)
    assert prompt_res.status_code == 200
    data = prompt_res.json()
    session_id = data["session_id"]

    # Verify session appears in Eva's sessions list
    sess_list = client.get("/api/v1/chat/sessions", headers=headers).json()
    eva_sess_ids = [s["session_id"] for s in sess_list]
    assert session_id in eva_sess_ids
