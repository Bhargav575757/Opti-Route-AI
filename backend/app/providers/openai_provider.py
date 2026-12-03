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

logger = logging.getLogger("optiroute.providers.openai")

class OpenAIProvider(BaseLLMProvider):
    def __init__(self):
        self.mock_fallback = MockLLMProvider()
        self.api_key = settings.OPENAI_API_KEY
        self.client = None
        self.is_configured = bool(self.api_key and len(self.api_key.strip()) > 5)
        
        if self.is_configured:
            try:
                from openai import AsyncOpenAI
                self.client = AsyncOpenAI(
                    api_key=self.api_key,
                    timeout=settings.PROVIDER_TIMEOUT_SECONDS,
                    max_retries=settings.PROVIDER_MAX_RETRIES,
                )
            except Exception as e:
                logger.warning(f"Could not initialize OpenAI client: {e}")
                self.client = None
                self.is_configured = False

    async def generate_response(self, prompt: str, model_name: str, **kwargs) -> Dict[str, Any]:
        if not self.is_configured or not self.client:
            if settings.ALLOW_MOCK_FALLBACK:
                logger.info("OpenAI API key not configured. Using explicit mock fallback.")
                res = await self.mock_fallback.generate_response(prompt, model_name, **kwargs)
                res["provider"] = "mock (fallback: openai key not configured)"
                res["is_mock"] = True
                res["is_fallback"] = True
                return res
            raise ProviderAuthError("OpenAI API key is missing or invalid.")

        start_time = time.time()
        try:
            target_model = model_name if model_name.startswith("gpt") else "gpt-3.5-turbo"
            req_timeout = kwargs.get("timeout", settings.PROVIDER_TIMEOUT_SECONDS)
            response = await self.client.chat.completions.create(
                model=target_model,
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
                "provider": "openai",
                "model": target_model,
                "is_mock": False
            }
        except Exception as e:
            err_msg = str(e)
            logger.error(f"OpenAI API execution error: {err_msg}")
            
            if settings.ALLOW_MOCK_FALLBACK:
                res = await self.mock_fallback.generate_response(prompt, model_name, **kwargs)
                res["provider"] = f"mock (fallback: openai error - {err_msg[:40]})"
                res["is_mock"] = True
                res["is_fallback"] = True
                res["fallback_reason"] = err_msg
                return res
            
            if "timeout" in err_msg.lower():
                raise ProviderTimeoutError(f"OpenAI request timed out: {err_msg}")
            raise ProviderUnavailableError(f"OpenAI service unavailable: {err_msg}")

    async def health_check(self) -> Dict[str, Any]:
        if not self.is_configured:
            return {
                "provider": "openai",
                "status": "unconfigured",
                "available": False,
                "message": "OPENAI_API_KEY is not set."
            }
        try:
            await self.client.models.list()
            return {
                "provider": "openai",
                "status": "healthy",
                "available": True,
                "configured_key": f"{self.api_key[:6]}...{self.api_key[-4:]}" if self.api_key else ""
            }
        except Exception as e:
            return {
                "provider": "openai",
                "status": "unreachable",
                "available": False,
                "error": str(e)[:60]
            }
