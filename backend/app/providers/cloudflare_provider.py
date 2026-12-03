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

logger = logging.getLogger("optiroute.providers.cloudflare")

CLOUDFLARE_API_BASE = "https://api.cloudflare.com/client/v4"


class CloudflareProvider(BaseLLMProvider):
    def __init__(self):
        self.api_token = settings.CLOUDFLARE_API_TOKEN
        self.account_id = settings.CLOUDFLARE_ACCOUNT_ID
        self.is_configured = bool(
            self.api_token
            and self.account_id
            and len(self.api_token.strip()) > 10
            and len(self.account_id.strip()) > 10
        )

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

    async def generate_response(self, prompt: str, model_name: str, **kwargs) -> Dict[str, Any]:
        if not self.is_configured:
            raise ProviderAuthError("CLOUDFLARE_API_TOKEN or CLOUDFLARE_ACCOUNT_ID is missing.")

        target_model = model_name or (
            settings.cloudflare_models[0] if settings.cloudflare_models else "@cf/meta/llama-3.1-8b-instruct"
        )
        url = f"{CLOUDFLARE_API_BASE}/accounts/{self.account_id}/ai/run/{target_model}"
        payload = {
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
                res = await client.post(url, headers=self._headers(), json=payload)

            latency = (time.time() - start_time) * 1000
            if res.status_code in (401, 403):
                raise ProviderAuthError(f"Cloudflare auth error ({res.status_code}): {res.text[:200]}")
            if res.status_code != 200:
                raise ProviderUnavailableError(f"Cloudflare API HTTP {res.status_code}: {res.text[:250]}")

            data = res.json()
            if not data.get("success", True):
                raise ProviderUnavailableError(f"Cloudflare error: {data.get('errors')}")

            result = data.get("result") or {}
            content = (
                result.get("response")
                or (result.get("choices", [{}])[0].get("message", {}).get("content") if isinstance(result.get("choices"), list) else "")
                or ""
            ).strip()
            usage = result.get("usage") or {}
            return {
                "response_text": content,
                "input_tokens": int(usage.get("prompt_tokens") or 0),
                "output_tokens": int(usage.get("completion_tokens") or 0),
                "latency_ms": round(latency, 2),
                "provider": "cloudflare",
                "model": target_model,
                "is_mock": False,
            }
        except ProviderAuthError:
            raise
        except httpx.TimeoutException as e:
            raise ProviderTimeoutError(f"Cloudflare request timed out: {e}")
        except ProviderUnavailableError:
            raise
        except Exception as e:
            raise ProviderUnavailableError(f"Cloudflare API error ({target_model}): {e}")

    async def health_check(self) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "provider": "cloudflare",
                "status": "unconfigured",
                "available": False,
                "message": "CLOUDFLARE_API_TOKEN or CLOUDFLARE_ACCOUNT_ID is not configured.",
            }
        try:
            url = f"{CLOUDFLARE_API_BASE}/accounts/{self.account_id}/ai/models/search"
            async with httpx.AsyncClient(timeout=6.0) as client:
                res = await client.get(url, headers=self._headers(), params={"per_page": 1})
            if res.status_code == 200 and res.json().get("success", False):
                return {
                    "provider": "cloudflare",
                    "status": "healthy",
                    "available": True,
                    "configured_key": f"{self.api_token[:6]}...{self.api_token[-4:]}",
                }
            return {
                "provider": "cloudflare",
                "status": "auth_error" if res.status_code in (401, 403) else "unreachable",
                "available": False,
                "error": f"HTTP {res.status_code}: {res.text[:150]}",
                "configured_key": f"{self.api_token[:6]}...{self.api_token[-4:]}",
            }
        except Exception as e:
            return {
                "provider": "cloudflare",
                "status": "unreachable",
                "available": False,
                "error": str(e)[:120],
            }
