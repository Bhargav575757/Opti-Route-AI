import uuid
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import Settings, _DEV_FALLBACK_SECRET
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.user import User


def test_public_registration_always_creates_standard_user_and_ignores_admin_role():
    client = TestClient(app)

    # 1) Normal registration -> role == 'user'
    email1 = f"std_{uuid.uuid4().hex[:8]}@example.com"
    r1 = client.post(
        "/api/v1/auth/register",
        json={
            "email": email1,
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "full_name": "Standard User",
        },
    )
    assert r1.status_code == 201, r1.text
    assert r1.json()["user"]["role"] == "user"

    # 2) Attempted privilege escalation with role='admin' -> forced to 'user'
    email2 = f"esc_{uuid.uuid4().hex[:8]}@example.com"
    r2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": email2,
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "full_name": "Escalation Attempt",
            "role": "admin",
        },
    )
    assert r2.status_code == 201, r2.text
    assert r2.json()["user"]["role"] == "user"

    # Attempting admin-only endpoint must fail with 403 Forbidden
    token = r2.json()["access_token"]
    admin_try = client.put(
        "/api/v1/settings",
        json={"quality_threshold": 82.0},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert admin_try.status_code == 403


def test_legitimate_admin_login_still_works():
    client = TestClient(app)
    admin_email = f"legit_admin_{uuid.uuid4().hex[:8]}@optiroute.ai"
    db = SessionLocal()
    try:
        db.add(
            User(
                email=admin_email,
                hashed_password=hash_password("AdminStrong123!"),
                full_name="Legit Admin",
                role="admin",
                plan_tier="enterprise",
                is_active=True,
            )
        )
        db.commit()
    finally:
        db.close()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": admin_email, "password": "AdminStrong123!"},
    )
    assert login.status_code == 200, login.text
    assert login.json()["user"]["role"] == "admin"
    token = login.json()["access_token"]

    res = client.put(
        "/api/v1/settings",
        json={"quality_threshold": 75.0},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200


def test_secret_key_production_vs_development_validation():
    # Production without strong SECRET_KEY must fail
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="production", SECRET_KEY=_DEV_FALLBACK_SECRET, _env_file=None)

    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="production", SECRET_KEY="too_short_secret", _env_file=None)

    # Production with wildcard CORS must fail
    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            SECRET_KEY="a" * 40,
            ALLOWED_ORIGINS="*",
            _env_file=None,
        )

    # Production with strong SECRET_KEY and explicit origin succeeds
    prod_cfg = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="x" * 48,
        ALLOWED_ORIGINS="https://optiroute-demo.vercel.app",
        _env_file=None,
    )
    assert prod_cfg.allowed_origins_list == ["https://optiroute-demo.vercel.app"]

    # Local development startup works with default dev config
    dev_cfg = Settings(ENVIRONMENT="development", _env_file=None)
    assert "http://localhost:3000" in dev_cfg.allowed_origins_list


def test_cors_localhost_explicit_origin_and_reject_unapproved():
    client = TestClient(app)

    # Localhost origin allowed
    r_local = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert r_local.headers.get("access-control-allow-origin") == "http://localhost:3000"

    # Unapproved origin rejected (no allow-origin header returned)
    r_evil = client.options(
        "/api/v1/health",
        headers={
            "Origin": "https://unapproved-attacker.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert r_evil.headers.get("access-control-allow-origin") is None

    # Explicitly configured origin in ALLOWED_ORIGINS
    from app.core.config import settings
    orig_val = settings.ALLOWED_ORIGINS
    try:
        settings.ALLOWED_ORIGINS = "https://optiroute-demo.vercel.app"
        from fastapi import FastAPI
        from fastapi.middleware.cors import CORSMiddleware
        custom_app = FastAPI()
        custom_app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.allowed_origins_list,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        @custom_app.get("/ping")
        def ping():
            return {"ok": True}

        c2 = TestClient(custom_app)
        r_ok = c2.get("/ping", headers={"Origin": "https://optiroute-demo.vercel.app"})
        assert r_ok.headers.get("access-control-allow-origin") == "https://optiroute-demo.vercel.app"
        r_bad = c2.get("/ping", headers={"Origin": "https://other.example.com"})
        assert r_bad.headers.get("access-control-allow-origin") is None
    finally:
        settings.ALLOWED_ORIGINS = orig_val
