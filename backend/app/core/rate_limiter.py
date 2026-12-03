import time
import logging
from fastapi import Request, HTTPException, status
from app.core.redis import cache_manager

logger = logging.getLogger("optiroute.rate_limiter")

class RateLimiter:
    """
    Sliding window rate limiter using Redis / InMemoryCache.
    """
    def __init__(self, requests_limit: int = 60, window_seconds: int = 60):
        self.requests_limit = requests_limit
        self.window_seconds = window_seconds

    async def is_allowed(self, client_key: str) -> bool:
        now = int(time.time())
        window_key = f"ratelimit:{client_key}:{now // self.window_seconds}"
        try:
            if cache_manager.use_redis and cache_manager.redis_client:
                current = await cache_manager.redis_client.incr(window_key)
                if current == 1:
                    await cache_manager.redis_client.expire(window_key, self.window_seconds * 2)
                return current <= self.requests_limit
            else:
                # In-memory rate limiting
                val_str = await cache_manager.in_memory.get(window_key)
                count = int(val_str) if val_str else 0
                count += 1
                await cache_manager.in_memory.set(window_key, str(count), ex=self.window_seconds * 2)
                return count <= self.requests_limit
        except Exception as e:
            logger.warning(f"Rate limiting check encountered error: {e}. Allowing request.")
            return True

def create_rate_limit_dependency(requests_limit: int = 60, window_seconds: int = 60):
    limiter = RateLimiter(requests_limit=requests_limit, window_seconds=window_seconds)

    async def dependency(request: Request):
        client_ip = request.client.host if request.client else "127.0.0.1"
        endpoint = request.url.path
        client_key = f"{client_ip}:{endpoint}"
        
        allowed = await limiter.is_allowed(client_key)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Maximum {requests_limit} requests per {window_seconds} seconds allowed."
            )

    return dependency

