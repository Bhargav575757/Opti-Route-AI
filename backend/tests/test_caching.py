import pytest
import asyncio
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.core.redis import InMemoryCache, RedisCacheManager
from app.services.cache_service import cache_service
from app.models.cache_entry import CacheEntry

client = TestClient(app)

@pytest.mark.asyncio
async def test_in_memory_cache_ttl_expiration():
    mem = InMemoryCache()
    # Set with 1-second TTL
    await mem.set("optiroute:cache:test_key", "sample_cached_value", ex=1)
    
    # Immediate get -> Hit
    val = await mem.get("optiroute:cache:test_key")
    assert val == "sample_cached_value"

    # Wait for TTL to expire
    await asyncio.sleep(1.1)
    expired_val = await mem.get("optiroute:cache:test_key")
    assert expired_val is None

@pytest.mark.asyncio
async def test_scoped_deletion_protects_unrelated_data():
    mem = InMemoryCache()
    # Set an optiroute key and an unrelated application key
    await mem.set("optiroute:cache:abc123", "optiroute_value")
    await mem.set("unrelated_app:session:xyz", "user_session_data")

    # Clear scoped keys
    await mem.clear(pattern="optiroute:*")

    # OptiRoute key should be gone, unrelated key MUST remain preserved
    assert await mem.get("optiroute:cache:abc123") is None
    assert await mem.get("unrelated_app:session:xyz") == "user_session_data"

@pytest.mark.asyncio
async def test_cache_persistence_in_database():
    db = SessionLocal()
    test_prompt = "What is the boiling point of nitrogen in celsius?"
    
    payload = {
        "response": "The boiling point of nitrogen is approximately -195.8 degrees Celsius.",
        "complexity": "SIMPLE",
        "selected_model": "mock-fast",
        "final_model": "mock-fast",
        "cost_saved": 0.0042
    }

    # Cache response with DB synchronization
    await cache_service.cache_response(test_prompt, payload, ttl=300, db=db)

    # Verify CacheEntry row exists in database
    cache_key = cache_service.generate_cache_key(test_prompt)
    entry = db.query(CacheEntry).filter(CacheEntry.cache_key == cache_key).first()
    assert entry is not None
    assert entry.model_used == "mock-fast"
    assert "nitrogen" in entry.prompt_snippet.lower()
    assert entry.hit_count == 1

    # Simulate Cache Hit retrieval
    cached_res = await cache_service.get_cached_response(test_prompt, db=db)
    assert cached_res is not None
    assert "boiling point" in cached_res["response"]

    # Verify hit count incremented in DB
    db.refresh(entry)
    assert entry.hit_count >= 2

    # Clean up entry
    await cache_service.delete_entry(cache_key, db=db)
    deleted_entry = db.query(CacheEntry).filter(CacheEntry.cache_key == cache_key).first()
    assert deleted_entry is None
    db.close()

def test_cache_stats_endpoint():
    res = client.get("/api/v1/cache/stats")
    assert res.status_code == 200
    data = res.json()
    assert "type" in data
    assert "hits" in data
    assert "misses" in data
    assert "hit_rate" in data

