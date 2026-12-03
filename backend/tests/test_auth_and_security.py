import pytest
from datetime import timedelta
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token

client = TestClient(app)

def test_argon2_password_hashing():
    pw = "SuperSecretPassword123!"
    hashed = hash_password(pw)
    assert hashed.startswith("$argon2") or hashed.startswith("$2")
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPassword!", hashed) is False

def test_jwt_token_creation_and_expiration():
    claims = {"sub": "999", "email": "test@optiroute.ai", "role": "user"}
    token = create_access_token(claims, expires_delta=timedelta(minutes=15))
    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "999"
    assert decoded["email"] == "test@optiroute.ai"
    assert decoded["role"] == "user"
    assert "exp" in decoded

    # Test expired token
    expired_token = create_access_token(claims, expires_delta=timedelta(seconds=-10))
    assert decode_access_token(expired_token) is None

def test_user_registration_and_login_flow():
    email = f"secure_user_{id(client)}@optiroute.ai"
    reg_payload = {
        "email": email,
        "password": "StrongPassword2026!",
        "full_name": "Test Secure User"
    }
    # Register
    res = client.post("/api/v1/auth/register", json=reg_payload)
    assert res.status_code == 201
    data = res.json()
    assert "access_token" in data
    assert data["user"]["email"] == email

    # Duplicate registration blocked
    dup_res = client.post("/api/v1/auth/register", json=reg_payload)
    assert dup_res.status_code == 400

    # Login Success
    login_res = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassword2026!"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Login Failure (bad password)
    bad_login = client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPassword!"})
    assert bad_login.status_code == 401

    # Protected me endpoint with valid token
    headers = {"Authorization": f"Bearer {token}"}
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["email"] == email

def test_auth_me_unauthenticated_rejects_without_fallback():
    # Calling /auth/me with no token MUST return 401 Unauthorized (No demo-admin fallback)
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401
    assert "detail" in res.json()

    # Calling /auth/me with invalid/forged token MUST return 401
    bad_headers = {"Authorization": "Bearer token_1_forged12345"}
    bad_res = client.get("/api/v1/auth/me", headers=bad_headers)
    assert bad_res.status_code == 401

def test_role_based_access_control():
    db = SessionLocal()
    # Create regular user and admin user
    user_email = f"regular_{id(db)}@optiroute.ai"
    admin_email = f"admin_{id(db)}@optiroute.ai"
    
    u_reg = client.post("/api/v1/auth/register", json={
        "email": user_email, "password": "Password123!", "full_name": "Regular User", "role": "user"
    })
    user_token = u_reg.json()["access_token"]
    
    # Directly promote admin in DB for test
    admin_user = User(
        email=admin_email,
        hashed_password=hash_password("AdminPass123!"),
        full_name="Admin Security",
        role="admin",
        plan_tier="enterprise"
    )
    db.add(admin_user)
    db.commit()
    db.refresh(admin_user)
    
    admin_login = client.post("/api/v1/auth/login", json={"email": admin_email, "password": "AdminPass123!"})
    admin_token = admin_login.json()["access_token"]
    db.close()

    # Regular user attempting admin endpoint (PUT /settings) -> 403 Forbidden
    reg_headers = {"Authorization": f"Bearer {user_token}"}
    res_forbidden = client.put("/api/v1/settings", json={"quality_threshold": 80.0}, headers=reg_headers)
    assert res_forbidden.status_code == 403

    # Admin user attempting admin endpoint (PUT /settings) -> 200 OK
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    res_ok = client.put("/api/v1/settings", json={"quality_threshold": 80.0}, headers=admin_headers)
    assert res_ok.status_code == 200
    assert res_ok.json()["quality_threshold"] == 80.0

