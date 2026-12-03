import time
import logging
import httpx
from typing import Dict, Any
from app.providers.base_provider import (
    BaseLLMProvider,
    CLEAN_RESPONSE_SYSTEM_PROMPT,
    ProviderAuthError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from app.core.config import settings

logger = logging.getLogger("optiroute.providers.grok")

XAI_BASE_URL = "https://api.x.ai/v1"


class GrokProvider(BaseLLMProvider):
    """Official xAI Grok API provider (https://api.x.ai/v1)."""

    def __init__(self):
        self.api_key = settings.xai_api_key
        self.is_configured = bool(
            self.api_key and len(self.api_key.strip()) > 5 and not self.api_key.startswith("your_")
        )

    def _map_model(self, model_name: str) -> str:
        lower = (model_name or "").strip().lower()
        if not lower or lower in ("grok", "xai"):
            return "grok-3-mini"
        if "mini" in lower or "simple" in lower:
            return "grok-3-mini"
        if "fast" in lower or "moderate" in lower or "balanced" in lower:
            return "grok-3-fast"
        if "complex" in lower or "advanced" in lower:
            return "grok-3"
        return model_name

    async def generate_response(self, prompt: str, model_name: str, **kwargs) -> Dict[str, Any]:
        if not self.is_configured:
            raise ProviderAuthError("XAI_API_KEY / GROK_API_KEY is missing or unconfigured.")

        actual_model = self._map_model(model_name)
        url = f"{XAI_BASE_URL}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": actual_model,
            "messages": [
                {"role": "system", "content": CLEAN_RESPONSE_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": kwargs.get("max_tokens", 1000),
        }

        start_time = time.time()
        req_timeout = kwargs.get("timeout", settings.PROVIDER_TIMEOUT_SECONDS)
        try:
            async with httpx.AsyncClient(timeout=req_timeout) as client:
                res = await client.post(url, headers=headers, json=payload)

            latency = (time.time() - start_time) * 1000
            if res.status_code in (401, 403) or (
                res.status_code == 400 and "api key" in res.text.lower()
            ):
                raise ProviderAuthError(f"xAI Grok auth error ({res.status_code}): {res.text[:200]}")
            if res.status_code != 200:
                raise ProviderUnavailableError(f"xAI Grok API HTTP {res.status_code}: {res.text[:250]}")

            data = res.json()
            choices = data.get("choices") or []
            content = (choices[0].get("message", {}).get("content") or "").strip() if choices else ""
            usage = data.get("usage") or {}
            return {
                "response_text": content,
                "input_tokens": int(usage.get("prompt_tokens") or 0),
                "output_tokens": int(usage.get("completion_tokens") or 0),
                "latency_ms": round(latency, 2),
                "provider": "grok",
                "model": data.get("model") or actual_model,
                "is_mock": False,
            }
        except ProviderAuthError:
            raise
        except httpx.TimeoutException as e:
            raise ProviderTimeoutError(f"xAI Grok request timed out: {e}")
        except ProviderUnavailableError:
            raise
        except Exception as e:
            raise ProviderUnavailableError(f"xAI Grok API error: {e}")

    async def health_check(self) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "provider": "grok",
                "status": "unconfigured",
                "available": False,
                "message": "XAI_API_KEY / GROK_API_KEY is not configured.",
            }
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                res = await client.get(
                    f"{XAI_BASE_URL}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
            if res.status_code == 200:
                models = res.json().get("data", [])
                return {
                    "provider": "grok",
                    "status": "healthy",
                    "available": True,
                    "model_count": len(models),
                }
            is_auth_err = res.status_code in (401, 403) or (
                res.status_code == 400 and "api key" in res.text.lower()
            )
            return {
                "provider": "grok",
                "status": "auth_error" if is_auth_err else "unreachable",
                "available": False,
                "error": f"HTTP {res.status_code}: {res.text[:150]}",
            }
        except Exception as e:
            return {
                "provider": "grok",
                "status": "unreachable",
                "available": False,
                "error": str(e)[:120],
            }
