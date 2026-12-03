import asyncio
import time
import logging
from typing import Dict, Any, Optional
from app.providers.base_provider import (
    BaseLLMProvider, 
    CLEAN_RESPONSE_SYSTEM_PROMPT,
    ProviderAuthError, 
    ProviderTimeoutError, 
    ProviderUnavailableError
)
from app.providers.mock_provider import MockLLMProvider
from app.core.config import settings

logger = logging.getLogger("optiroute.providers.groq")

class GroqProvider(BaseLLMProvider):
    def __init__(self):
        self.mock_fallback = MockLLMProvider()
        self.api_key = settings.GROQ_API_KEY or settings.GROK_API_KEY
        self.client = None
        self._loop = None
        self.is_configured = bool(self.api_key and len(self.api_key.strip()) > 5 and not self.api_key.startswith("your_"))
        if self.is_configured:
            self._init_client()

    def _init_client(self):
        try:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(
                api_key=self.api_key,
                base_url="https://api.groq.com/openai/v1",
                timeout=settings.PROVIDER_TIMEOUT_SECONDS,
                max_retries=settings.PROVIDER_MAX_RETRIES,
            )
            try:
                self._loop = asyncio.get_running_loop()
            except RuntimeError:
                self._loop = None
        except Exception as e:
            logger.warning(f"Failed to initialize Groq/Grok client: {e}")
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

    def _map_model(self, model_name: str) -> str:
        lower = model_name.lower()
        if "gpt-oss-120b" in lower or "complex" in lower or "advanced" in lower:
            return "openai/gpt-oss-120b"
        elif "qwen" in lower or "moderate" in lower or "balanced" in lower:
            return "qwen/qwen3.8-27b"
        elif "gpt-oss-20b" in lower or "simple" in lower or "fast" in lower:
            return "openai/gpt-oss-20b"
        elif "groq" in lower or "grok" in lower:
            return "qwen/qwen3.8-27b"
        return model_name

    async def generate_response(self, prompt: str, model_name: str, **kwargs) -> Dict[str, Any]:
        if not self.is_configured or not self.client:
            if settings.ALLOW_MOCK_FALLBACK:
                logger.info("Groq API key unconfigured or invalid. Using explicit mock fallback.")
                res = await self.mock_fallback.generate_response(prompt, model_name, **kwargs)
                res["provider"] = "mock (fallback: groq key not configured)"
                res["is_mock"] = True
                res["is_fallback"] = True
                return res
            raise ProviderAuthError("Groq API key is missing or unconfigured.")

        actual_model = self._map_model(model_name)
        start_time = time.time()
        try:
            req_timeout = kwargs.get("timeout", settings.PROVIDER_TIMEOUT_SECONDS)
            client = self._get_client()
            response = await client.chat.completions.create(
                model=actual_model,
                messages=[
                    {"role": "system", "content": CLEAN_RESPONSE_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=kwargs.get("max_tokens", 1000),
                timeout=req_timeout,
            )
            latency = (time.time() - start_time) * 1000
            content = response.choices[0].message.content or ""
            usage = response.usage
            return {
                "response_text": content,
                "input_tokens": usage.prompt_tokens if usage else len(prompt.split()) * 2,
                "output_tokens": usage.completion_tokens if usage else len(content.split()) * 2,
                "latency_ms": round(latency, 2),
                "provider": "groq",
                "model": actual_model,
                "is_mock": False
            }
        except Exception as e:
            err_msg = str(e)
            logger.error(f"Groq API call error: {err_msg}")
            
            if settings.ALLOW_MOCK_FALLBACK:
                res = await self.mock_fallback.generate_response(prompt, model_name, **kwargs)
                res["provider"] = f"mock (fallback: groq error - {err_msg[:40]})"
                res["is_mock"] = True
                res["is_fallback"] = True
                res["fallback_reason"] = err_msg
                return res
            
            if "timeout" in err_msg.lower():
                raise ProviderTimeoutError(f"Groq request timed out: {err_msg}")
            raise ProviderUnavailableError(f"Groq API unavailable: {err_msg}")

    async def health_check(self) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "provider": "groq",
                "status": "unconfigured",
                "available": False,
                "message": "GROQ_API_KEY is not configured."
            }
        try:
            await self.client.models.list()
            return {
                "provider": "groq",
                "status": "healthy",
                "available": True,
                "configured_key": f"{self.api_key[:6]}...{self.api_key[-4:]}" if self.api_key else ""
            }
        except Exception as e:
            return {
                "provider": "groq",
                "status": "unreachable",
                "available": False,
                "error": str(e)[:60],
                "configured_key": f"{self.api_key[:6]}...{self.api_key[-4:]}" if self.api_key else ""
            }
