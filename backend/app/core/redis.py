import asyncio
import time
import logging
from typing import Optional, Dict, Any, List
from app.core.config import settings

logger = logging.getLogger("optiroute.redis")

class InMemoryCache:
    """Fallback in-memory cache with true TTL expiration support."""
    def __init__(self):
        # Maps key -> (value, expire_timestamp_or_None)
        self._store: Dict[str, tuple[str, Optional[float]]] = {}
        self.hits = 0
        self.misses = 0

    def _purge_expired(self, key: str) -> bool:
        """Returns True if key was expired and removed."""
        if key in self._store:
            val, expire_at = self._store[key]
            if expire_at is not None and time.time() > expire_at:
                del self._store[key]
                return True
        return False

    async def get(self, key: str) -> Optional[str]:
        if self._purge_expired(key):
            self.misses += 1
            return None
        
        entry = self._store.get(key)
        if entry is not None:
            self.hits += 1
            return entry[0]
        
        self.misses += 1
        return None

    async def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        expire_at = (time.time() + ex) if ex is not None and ex > 0 else None
        self._store[key] = (value, expire_at)
        return True

    async def delete(self, key: str) -> bool:
        if key in self._store:
            del self._store[key]
            return True
        return False

    async def clear(self, pattern: str = "optiroute:*") -> bool:
        """
        Clears only keys matching pattern, avoiding wiping all keys.
        """
        keys_to_delete = [
            k for k in list(self._store.keys()) 
            if pattern == "*" or k.startswith("optiroute:") or k.startswith(pattern.rstrip("*"))
        ]
        for k in keys_to_delete:
            self._store.pop(k, None)
        return True

    async def get_keys(self, pattern: str = "*") -> List[str]:
        # Purge any expired keys first
        now = time.time()
        expired = [k for k, (_, exp) in self._store.items() if exp is not None and now > exp]
        for k in expired:
            self._store.pop(k, None)
            
        if pattern == "*":
            return list(self._store.keys())
        prefix = pattern.rstrip("*")
        return [k for k in self._store.keys() if k.startswith(prefix)]

    async def get_stats(self) -> dict:
        now = time.time()
        # Clean expired
        expired = [k for k, (_, exp) in self._store.items() if exp is not None and now > exp]
        for k in expired:
            self._store.pop(k, None)

        cache_keys = [k for k in self._store.keys() if k.startswith("optiroute:")]
        total = self.hits + self.misses
        hit_rate = round((self.hits / total * 100), 2) if total > 0 else 0.0
        return {
            "type": "in_memory_fallback",
            "connected": True,
            "total_keys": len(cache_keys) if cache_keys else len(self._store),
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": hit_rate
        }

class RedisCacheManager:
    def __init__(self):
        self.redis_client = None
        self.in_memory = InMemoryCache()
        self.use_redis = False
        self._last_reconnect_attempt = 0.0
        self._reconnect_interval = 15.0  # seconds
        self._loop = None

    async def init(self):
        self._last_reconnect_attempt = time.time()
        try:
            import redis.asyncio as aioredis
            client = aioredis.from_url(
                settings.REDIS_URL, 
                decode_responses=True,
                socket_connect_timeout=2.0
            )
            await client.ping()
            self.redis_client = client
            self.use_redis = True
            try:
                self._loop = asyncio.get_running_loop()
            except RuntimeError:
                self._loop = None
            logger.info("Connected to Redis successfully.")
        except Exception as e:
            logger.warning(f"Redis connection unavailable ({type(e).__name__}). Falling back to in-memory cache manager.")
            self.use_redis = False

    async def _ensure_redis(self) -> bool:
        try:
            current_loop = asyncio.get_running_loop()
        except RuntimeError:
            current_loop = None

        if self.use_redis and self.redis_client:
            if self._loop is not None and current_loop is not self._loop:
                # Re-bind client to the new running event loop (e.g. across TestClient/pytest loops)
                await self.init()
            return self.use_redis and self.redis_client is not None

        if time.time() - self._last_reconnect_attempt >= self._reconnect_interval:
            await self.init()
        return self.use_redis and self.redis_client is not None

    async def get(self, key: str) -> Optional[str]:
        if await self._ensure_redis():
            try:
                val = await self.redis_client.get(key)
                if val is not None:
                    await self.redis_client.incr("optiroute:stats:hits")
                    return val
                await self.redis_client.incr("optiroute:stats:misses")
                return None
            except Exception as e:
                logger.warning(f"Redis get failed ({type(e).__name__}). Checking in-memory fallback.")
                self.use_redis = False
        return await self.in_memory.get(key)

    async def set(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        ttl = ttl if ttl is not None else settings.DEFAULT_CACHE_TTL
        if await self._ensure_redis():
            try:
                await self.redis_client.set(key, value, ex=ttl)
                return True
            except Exception as e:
                logger.warning(f"Redis set failed ({type(e).__name__}). Writing to in-memory fallback.")
                self.use_redis = False
        return await self.in_memory.set(key, value, ex=ttl)

    async def delete(self, key: str) -> bool:
        res = False
        if self.use_redis and self.redis_client:
            try:
                deleted = await self.redis_client.delete(key)
                res = deleted > 0
            except Exception:
                pass
        mem_res = await self.in_memory.delete(key)
        return res or mem_res

    async def clear(self, pattern: str = "optiroute:*") -> bool:
        """
        Clears ONLY keys with 'optiroute:*' prefix to protect unrelated data on Redis.
        """
        if self.use_redis and self.redis_client:
            try:
                keys_to_del = []
                async for k in self.redis_client.scan_iter(match=pattern):
                    keys_to_del.append(k)
                if keys_to_del:
                    # Delete in chunks of 500
                    for i in range(0, len(keys_to_del), 500):
                        await self.redis_client.delete(*keys_to_del[i:i+500])
                logger.info(f"Cleared {len(keys_to_del)} OptiRoute keys from Redis.")
            except Exception as e:
                logger.warning(f"Error clearing scoped keys from Redis: {e}")
        return await self.in_memory.clear(pattern=pattern)

    async def get_stats(self) -> dict:
        if await self._ensure_redis():
            try:
                info = await self.redis_client.info()
                hits_str = await self.redis_client.get("optiroute:stats:hits")
                misses_str = await self.redis_client.get("optiroute:stats:misses")
                hits = int(hits_str or 0)
                misses = int(misses_str or 0)
                total = hits + misses
                hit_rate = round((hits / total * 100), 2) if total > 0 else 0.0
                
                # Count only optiroute cache keys
                optiroute_keys_count = 0
                async for _ in self.redis_client.scan_iter(match="optiroute:cache:*"):
                    optiroute_keys_count += 1

                return {
                    "type": "redis",
                    "connected": True,
                    "total_keys": optiroute_keys_count,
                    "hits": hits,
                    "misses": misses,
                    "hit_rate": hit_rate,
                    "used_memory_human": info.get("used_memory_human", "N/A")
                }
            except Exception as e:
                logger.warning(f"Error reading Redis stats: {e}")
        return await self.in_memory.get_stats()

cache_manager = RedisCacheManager()
