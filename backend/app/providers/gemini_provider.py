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

logger = logging.getLogger("optiroute.providers.gemini")

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class GeminiProvider(BaseLLMProvider):
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.is_configured = bool(
            self.api_key and len(self.api_key.strip()) > 10 and not self.api_key.startswith("your_")
        )

    def _normalize_model(self, model_name: str) -> str:
        if not model_name:
            return "gemini-2.5-flash"
        return model_name.replace("models/", "")

    async def generate_response(self, prompt: str, model_name: str, **kwargs) -> Dict[str, Any]:
        if not self.is_configured:
            raise ProviderAuthError("GEMINI_API_KEY is missing or unconfigured.")

        target_model = self._normalize_model(model_name)
        url = f"{GEMINI_BASE_URL}/models/{target_model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": CLEAN_RESPONSE_SYSTEM_PROMPT}]},
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": kwargs.get("max_tokens", 1000),
            },
        }
        start_time = time.time()
        req_timeout = kwargs.get("timeout", settings.PROVIDER_TIMEOUT_SECONDS)
        try:
            async with httpx.AsyncClient(timeout=req_timeout) as client:
                res = await client.post(url, params={"key": self.api_key}, json=payload)

            latency = (time.time() - start_time) * 1000
            if res.status_code in (401, 403):
                raise ProviderAuthError(f"Gemini auth error ({res.status_code}): {res.text[:200]}")
            if res.status_code != 200:
                raise ProviderUnavailableError(f"Gemini API HTTP {res.status_code}: {res.text[:250]}")

            data = res.json()
            candidates = data.get("candidates") or []
            parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
            content = "".join(p.get("text", "") for p in parts).strip()
            usage = data.get("usageMetadata", {})
            return {
                "response_text": content,
                "input_tokens": int(usage.get("promptTokenCount") or 0),
                "output_tokens": int(usage.get("candidatesTokenCount") or 0),
                "latency_ms": round(latency, 2),
                "provider": "gemini",
                "model": target_model,
                "is_mock": False,
            }
        except ProviderAuthError:
            raise
        except httpx.TimeoutException as e:
            raise ProviderTimeoutError(f"Gemini request timed out: {e}")
        except ProviderUnavailableError:
            raise
        except Exception as e:
            raise ProviderUnavailableError(f"Gemini API error: {e}")

    async def health_check(self) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "provider": "gemini",
                "status": "unconfigured",
                "available": False,
                "message": "GEMINI_API_KEY is not configured.",
            }
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                res = await client.get(f"{GEMINI_BASE_URL}/models", params={"key": self.api_key})
            if res.status_code == 200:
                models = [m.get("name", "").replace("models/", "") for m in res.json().get("models", [])]
                return {
                    "provider": "gemini",
                    "status": "healthy",
                    "available": True,
                    "model_count": len(models),
                    "configured_key": f"{self.api_key[:6]}...{self.api_key[-4:]}",
                }
            return {
                "provider": "gemini",
                "status": "auth_error" if res.status_code in (400, 401, 403) else "unreachable",
                "available": False,
                "error": f"HTTP {res.status_code}: {res.text[:150]}",
                "configured_key": f"{self.api_key[:6]}...{self.api_key[-4:]}",
            }
        except Exception as e:
            return {
                "provider": "gemini",
                "status": "unreachable",
                "available": False,
                "error": str(e)[:120],
            }
