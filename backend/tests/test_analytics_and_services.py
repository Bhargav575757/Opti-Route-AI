import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.request_log import RequestLog
from app.models.system_setting import SystemSetting

client = TestClient(app)

def test_analytics_uses_actual_database_data():
    db = SessionLocal()
    unique_req_id = f"req-analytics-{uuid.uuid4().hex[:10]}"
    req = RequestLog(
        request_id=unique_req_id,
        prompt="Test analytics prompt",
        response="Test analytics response",
        complexity="SIMPLE",
        initial_model="mock-fast",
        selected_model="mock-fast",
        cost=0.0003,
        cost_saved=0.005,
        latency_ms=120.0,
        quality_score=92.0
    )
    db.add(req)
    db.commit()

    # Query analytics overview
    res = client.get("/api/v1/analytics/overview")
    assert res.status_code == 200
    data = res.json()
    
    assert data["overview"]["total_requests"] >= 1
    assert data["overview"]["total_cost"] >= 0.0003
    # Verify timeline is aggregated from DB (dates format YYYY-MM-DD), not fake "Mon", "Tue"
    for pt in data["cost_timeline"]:
        assert len(pt["date"]) >= 8  # e.g. "2026-11-24"

    # Verify model usage reflects database records
    model_names = [m["name"] for m in data["model_usage"]]
    assert "mock-fast" in model_names
    db.close()

def test_system_settings_db_persistence():
    from app.models.user import User
    from app.core.security import hash_password
    admin_email = f"admin_{uuid.uuid4().hex[:8]}@optiroute.ai"
    db = SessionLocal()
    db.add(User(
        email=admin_email,
        hashed_password=hash_password("AdminPassword123!"),
        full_name="Settings Admin",
        role="admin",
        plan_tier="enterprise",
        is_active=True,
    ))
    db.commit()
    db.close()

    admin_login = client.post("/api/v1/auth/login", json={
        "email": admin_email, "password": "AdminPassword123!"
    })
    assert admin_login.status_code == 200
    token = admin_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Update settings
    new_threshold = 88.5
    put_res = client.put("/api/v1/settings", json={
        "quality_threshold": new_threshold,
        "routing_strategy": "performance_first"
    }, headers=headers)
    assert put_res.status_code == 200
    assert put_res.json()["quality_threshold"] == new_threshold

    # Verify persistence in Database table
    db = SessionLocal()
    row = db.query(SystemSetting).filter(SystemSetting.key == "quality_threshold").first()
    assert row is not None
    assert float(row.value) == new_threshold
    db.close()

def test_feedback_rating_validation():
    unique_req_id = f"req-feedback-{uuid.uuid4().hex[:10]}"
    res1 = client.post("/api/v1/feedback", json={
        "request_id": unique_req_id,
        "rating": 1,
        "comment": "Nice job!"
    })
    assert res1.status_code == 200
    assert res1.json()["rating"] == 1

    # Invalid rating (not 1 or -1)
    res_invalid = client.post("/api/v1/feedback", json={
        "request_id": unique_req_id,
        "rating": 5,
        "comment": "5 stars"
    })
    assert res_invalid.status_code == 400
