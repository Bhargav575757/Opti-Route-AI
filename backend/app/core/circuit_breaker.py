import time
import logging
from typing import Dict, Any, Optional
from app.core.config import settings
from app.core.redis import cache_manager

logger = logging.getLogger("optiroute.circuit_breaker")


class ProviderCircuitBreaker:
    """
    Redis-backed per-provider circuit breaker with safe in-memory fallback.
    Tracks repeated HTTP 429/503/timeout/connection failures and temporarily
    marks unhealthy providers unavailable for a configurable cooldown.
    """

    def __init__(self):
        # In-memory fallback store: provider -> {"failures": int, "open_until": float, "state": str}
        self._mem: Dict[str, Dict[str, Any]] = {}

    def _mem_entry(self, provider: str) -> Dict[str, Any]:
        key = provider.lower()
        if key not in self._mem:
            self._mem[key] = {"failures": 0, "open_until": 0.0, "state": "CLOSED"}
        return self._mem[key]

    def classify_failure(self, error_msg: str) -> Optional[str]:
        lower = (error_msg or "").lower()
        if any(t in lower for t in ("429", "rate limit", "rate-limit", "rate_limit_exceeded")):
            return "rate_limit"
        if any(t in lower for t in ("503", "high demand", "service unavailable", "unavailable")):
            return "overload"
        if any(t in lower for t in ("timed out", "timeout")):
            return "timeout"
        if any(t in lower for t in ("connection error", "nodename nor servname", "connect")):
            return "connection"
        return None

    def _is_trip_worthy(self, error_msg: str) -> bool:
        return self.classify_failure(error_msg) is not None

    async def get_state(self, provider: str) -> str:
        prov = provider.lower()
        now = time.time()

        if await cache_manager._ensure_redis():
            try:
                open_until_raw = await cache_manager.redis_client.get(f"optiroute:cb:{prov}:open_until")
                if open_until_raw is not None:
                    open_until = float(open_until_raw)
                    if now < open_until:
                        return "OPEN"
                    return "HALF_OPEN"
                return "CLOSED"
            except Exception as e:
                logger.warning(f"Circuit breaker Redis read failed ({type(e).__name__}); using in-memory fallback.")

        entry = self._mem_entry(prov)
        if entry["open_until"] > 0.0:
            if now < entry["open_until"]:
                return "OPEN"
            return "HALF_OPEN"
        return "CLOSED"

    def is_open_sync(self, provider: str) -> bool:
        """
        Fast synchronous check against in-memory mirror for router candidate filtering.
        """
        prov = provider.lower()
        entry = self._mem_entry(prov)
        return entry["open_until"] > time.time()

    async def is_available(self, provider: str) -> bool:
        state = await self.get_state(provider)
        return state != "OPEN"

    async def record_success(self, provider: str) -> str:
        prov = provider.lower()
        self._mem[prov] = {"failures": 0, "open_until": 0.0, "state": "CLOSED"}

        if await cache_manager._ensure_redis():
            try:
                await cache_manager.redis_client.delete(
                    f"optiroute:cb:{prov}:failures",
                    f"optiroute:cb:{prov}:open_until",
                )
            except Exception:
                pass
        return "CLOSED"

    async def record_failure(
        self,
        provider: str,
        error_msg: str,
        threshold: Optional[int] = None,
        cooldown_seconds: Optional[int] = None,
    ) -> str:
        prov = provider.lower()
        if not self._is_trip_worthy(error_msg):
            return await self.get_state(prov)

        fail_threshold = threshold if threshold is not None else settings.CIRCUIT_BREAKER_FAILURE_THRESHOLD
        cooldown = cooldown_seconds if cooldown_seconds is not None else settings.CIRCUIT_BREAKER_COOLDOWN_SECONDS
        now = time.time()

        # Always update in-memory mirror so sync router checks stay consistent
        entry = self._mem_entry(prov)
        if entry["open_until"] > 0.0 and now >= entry["open_until"]:
            # HALF_OPEN probe failed -> re-open immediately
            entry["failures"] = fail_threshold
        else:
            entry["failures"] += 1

        if entry["failures"] >= fail_threshold:
            entry["open_until"] = now + cooldown
            entry["state"] = "OPEN"
        else:
            entry["state"] = "CLOSED"

        if await cache_manager._ensure_redis():
            try:
                fail_key = f"optiroute:cb:{prov}:failures"
                open_key = f"optiroute:cb:{prov}:open_until"
                existing_open = await cache_manager.redis_client.get(open_key)
                if existing_open is not None and now >= float(existing_open):
                    failures = fail_threshold
                else:
                    failures = await cache_manager.redis_client.incr(fail_key)
                    await cache_manager.redis_client.expire(fail_key, cooldown * 2)

                if failures >= fail_threshold:
                    open_until = now + cooldown
                    await cache_manager.redis_client.set(open_key, str(open_until), ex=cooldown + 5)
                    entry["open_until"] = open_until
                    entry["state"] = "OPEN"
                    logger.warning(
                        f"[CIRCUIT BREAKER] provider={prov} state=OPEN cooldown={cooldown}s failures={failures}"
                    )
                    return "OPEN"
                return "CLOSED"
            except Exception as e:
                logger.warning(f"Circuit breaker Redis write failed ({type(e).__name__}); using in-memory fallback.")

        if entry["state"] == "OPEN":
            logger.warning(
                f"[CIRCUIT BREAKER] provider={prov} state=OPEN (in-memory) cooldown={cooldown}s failures={entry['failures']}"
            )
        return entry["state"]

    async def reset(self, provider: Optional[str] = None):
        if provider:
            await self.record_success(provider)
            return
        self._mem.clear()
        if await cache_manager._ensure_redis():
            try:
                keys = []
                async for k in cache_manager.redis_client.scan_iter(match="optiroute:cb:*"):
                    keys.append(k)
                if keys:
                    await cache_manager.redis_client.delete(*keys)
            except Exception:
                pass


circuit_breaker = ProviderCircuitBreaker()
