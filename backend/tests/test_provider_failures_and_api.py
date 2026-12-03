import pytest
import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.providers.base_provider import ProviderAuthError, ProviderUnavailableError
from app.providers.openai_provider import OpenAIProvider
from app.providers.groq_provider import GroqProvider
from app.core.config import settings

client = TestClient(app)

@pytest.mark.asyncio
async def test_provider_failure_when_mock_fallback_disabled():
    original_setting = settings.ALLOW_MOCK_FALLBACK
    settings.ALLOW_MOCK_FALLBACK = False
    try:
        # OpenAI with no valid key and mock fallback disabled must raise ProviderAuthError
        openai_p = OpenAIProvider()
        openai_p.is_configured = False
        with pytest.raises(ProviderAuthError):
            await openai_p.generate_response("Test prompt without mock fallback", "gpt-3.5-turbo")
    finally:
        settings.ALLOW_MOCK_FALLBACK = original_setting

def _create_admin_headers(prefix: str) -> dict:
    from app.core.database import SessionLocal
    from app.models.user import User
    from app.core.security import hash_password
    admin_email = f"{prefix}_{uuid.uuid4().hex[:8]}@optiroute.ai"
    db = SessionLocal()
    db.add(User(
        email=admin_email,
        hashed_password=hash_password("AdminPassword123!"),
        full_name="Admin",
        role="admin",
        plan_tier="enterprise",
        is_active=True,
    ))
    db.commit()
    db.close()
    login = client.post("/api/v1/auth/login", json={"email": admin_email, "password": "AdminPassword123!"})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_models_endpoint_admin_toggle():
    admin_headers = _create_admin_headers("mod_admin")

    # Fetch models
    models_res = client.get("/api/v1/models")
    assert models_res.status_code == 200
    models = models_res.json()
    assert len(models) > 0
    target_model_id = models[0]["id"]

    # Toggle model active -> false
    patch_res = client.patch(
        f"/api/v1/models/{target_model_id}?is_active=false", 
        headers=admin_headers
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["is_active"] is False

    # Restore to true
    patch_restore = client.patch(
        f"/api/v1/models/{target_model_id}?is_active=true", 
        headers=admin_headers
    )
    assert patch_restore.status_code == 200
    assert patch_restore.json()["is_active"] is True

def test_cache_single_key_eviction_api():
    admin_headers = _create_admin_headers("cache_admin")

    # Create a cache entry via prompt endpoint
    prompt_str = f"Explain photosynthesis {uuid.uuid4().hex[:8]}"
    res = client.post("/api/v1/prompt/process", json={"prompt": prompt_str})
    assert res.status_code == 200

    # Evict cache key
    key_hash = "some_random_eviction_test_key"
    del_res = client.delete(f"/api/v1/cache/{key_hash}", headers=admin_headers)
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "success"

def test_prompt_empty_input_validation():
    # Empty prompt must return 400
    empty_res = client.post("/api/v1/prompt/process", json={"prompt": "   "})
    assert empty_res.status_code == 400
    assert "empty" in empty_res.json()["detail"].lower()

