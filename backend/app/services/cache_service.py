import re
import json
import hashlib
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from app.core.redis import cache_manager
from app.models.cache_entry import CacheEntry

class CacheService:
    def __init__(self):
        self.cache_manager = cache_manager

    def normalize_prompt(self, prompt: str) -> str:
        clean = prompt.lower().strip()
        clean = re.sub(r'\s+', ' ', clean)
        clean = re.sub(r'[^\w\s]', '', clean)
        return clean

    def generate_cache_key(self, prompt: str) -> str:
        normalized = self.normalize_prompt(prompt)
        digest = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
        return f"optiroute:cache:{digest}"

    async def get_cached_response(self, prompt: str, db: Optional[Session] = None) -> Optional[Dict[str, Any]]:
        key = self.generate_cache_key(prompt)
        val = await self.cache_manager.get(key)
        if val:
            try:
                data = json.loads(val)
                # Update database persistence stats on cache hit
                if db:
                    try:
                        entry = db.query(CacheEntry).filter(CacheEntry.cache_key == key).first()
                        if entry:
                            entry.hit_count = (entry.hit_count or 0) + 1
                            entry.last_accessed_at = func.now()
                            db.commit()
                    except Exception:
                        db.rollback()
                return data
            except Exception:
                return None
        return None

    async def cache_response(
        self, 
        prompt: str, 
        response_payload: Dict[str, Any], 
        ttl: int = 3600,
        db: Optional[Session] = None
    ) -> bool:
        key = self.generate_cache_key(prompt)
        serialized = json.dumps(response_payload)
        success = await self.cache_manager.set(key, serialized, ttl=ttl)

        # Persist cache entry into SQL database table
        if db:
            try:
                entry = db.query(CacheEntry).filter(CacheEntry.cache_key == key).first()
                cost_saved = float(response_payload.get("cost_saved", 0.005))
                model_used = response_payload.get("final_model") or response_payload.get("selected_model", "unknown")
                resp_text = response_payload.get("response", "")
                
                if entry:
                    entry.response_snippet = resp_text[:500]
                    entry.model_used = model_used
                    entry.last_accessed_at = func.now()
                else:
                    new_entry = CacheEntry(
                        cache_key=key,
                        prompt_snippet=prompt[:250],
                        response_snippet=resp_text[:500],
                        model_used=model_used,
                        hit_count=1,
                        estimated_cost_saved=cost_saved
                    )
                    db.add(new_entry)
                db.commit()
            except Exception:
                db.rollback()

        return success

    async def delete_entry(self, key: str, db: Optional[Session] = None) -> bool:
        full_key = key if key.startswith("optiroute:cache:") else f"optiroute:cache:{key}"
        res1 = await self.cache_manager.delete(full_key)
        res2 = await self.cache_manager.delete(key)
        
        if db:
            try:
                db.query(CacheEntry).filter(
                    (CacheEntry.cache_key == full_key) | (CacheEntry.cache_key == key)
                ).delete(synchronize_session=False)
                db.commit()
            except Exception:
                db.rollback()
        return res1 or res2

    async def clear_cache(self, db: Optional[Session] = None) -> bool:
        success = await self.cache_manager.clear(pattern="optiroute:cache:*")
        if db:
            try:
                db.query(CacheEntry).delete()
                db.commit()
            except Exception:
                db.rollback()
        return success

    async def get_stats(self) -> Dict[str, Any]:
        return await self.cache_manager.get_stats()

cache_service = CacheService()
