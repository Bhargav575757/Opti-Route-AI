import asyncio
import time
import logging
from typing import Dict, Any
from app.providers.base_provider import (
    BaseLLMProvider,
    CLEAN_RESPONSE_SYSTEM_PROMPT,
    ProviderAuthError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from app.core.config import settings

logger = logging.getLogger("optiroute.providers.openrouter")


class OpenRouterProvider(BaseLLMProvider):
    def __init__(self):
        self.api_key = settings.OPENROUTER_API_KEY
        self.client = None
        self._loop = None
        self.is_configured = bool(
            self.api_key and len(self.api_key.strip()) > 10 and not self.api_key.startswith("your_")
        )
        if self.is_configured:
            self._init_client()

    def _init_client(self):
        try:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(
                api_key=self.api_key,
                base_url="https://openrouter.ai/api/v1",
                timeout=settings.PROVIDER_TIMEOUT_SECONDS,
                max_retries=settings.PROVIDER_MAX_RETRIES,
                default_headers={
                    "HTTP-Referer": "http://localhost:3000",
                    "X-Title": "OptiRoute AI",
                },
            )
            try:
                self._loop = asyncio.get_running_loop()
            except RuntimeError:
                self._loop = None
        except Exception as e:
            logger.warning(f"Failed to initialize OpenRouter client: {e}")
            self.client = None
            self.is_configured = False

    def _get_client(self):
        try:
            curr = asyncio.get_running_loop()
        except RuntimeError:
            curr = None
        if self.client is None or self._loop is None or self._loop.is_closed() or curr is not self._loop:
            self._init_client()
        return self.client

    async def generate_response(self, prompt: str, model_name: str, **kwargs) -> Dict[str, Any]:
        if not self.is_configured or not self.client:
            raise ProviderAuthError("OpenRouter API key is missing or unconfigured.")

        target_model = model_name or (
            settings.openrouter_models[0] if settings.openrouter_models else "google/gemma-4-26b-a4b-it:free"
        )
        start_time = time.time()
        try:
            req_timeout = kwargs.get("timeout", settings.PROVIDER_TIMEOUT_SECONDS)
            client = self._get_client()
            response = await client.chat.completions.create(
                model=target_model,
                messages=[
                    {"role": "system", "content": CLEAN_RESPONSE_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=kwargs.get("max_tokens", 1000),
                timeout=req_timeout,
            )
            latency = (time.time() - start_time) * 1000
            content = (response.choices[0].message.content or "").strip()
            usage = response.usage
            return {
                "response_text": content,
                "input_tokens": int(usage.prompt_tokens) if usage and usage.prompt_tokens is not None else 0,
                "output_tokens": int(usage.completion_tokens) if usage and usage.completion_tokens is not None else 0,
                "latency_ms": round(latency, 2),
                "provider": "openrouter",
                "model": target_model,
                "is_mock": False,
            }
        except Exception as e:
            err_msg = str(e)
            logger.error(f"OpenRouter API call error ({target_model}): {err_msg}")
            if "401" in err_msg or "unauthorized" in err_msg.lower() or "auth" in err_msg.lower():
                raise ProviderAuthError(f"OpenRouter auth failed: {err_msg}")
            if "timeout" in err_msg.lower():
                raise ProviderTimeoutError(f"OpenRouter request timed out: {err_msg}")
            raise ProviderUnavailableError(f"OpenRouter API error ({target_model}): {err_msg}")

    async def health_check(self) -> Dict[str, Any]:
        if not self.is_configured or not self.client:
            return {
                "provider": "openrouter",
                "status": "unconfigured",
                "available": False,
                "message": "OPENROUTER_API_KEY is not configured.",
            }
        try:
            models = await self.client.models.list()
            return {
                "provider": "openrouter",
                "status": "healthy",
                "available": True,
                "model_count": len(models.data) if getattr(models, "data", None) else 0,
                "configured_key": f"{self.api_key[:6]}...{self.api_key[-4:]}",
            }
        except Exception as e:
            return {
                "provider": "openrouter",
                "status": "unreachable",
                "available": False,
                "error": str(e)[:120],
                "configured_key": f"{self.api_key[:6]}...{self.api_key[-4:]}",
            }
