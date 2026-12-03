import time
import logging
import httpx
from typing import Dict, Any, Optional
from app.providers.base_provider import (
    BaseLLMProvider, 
    ProviderTimeoutError, 
    ProviderUnavailableError
)
from app.providers.mock_provider import MockLLMProvider
from app.core.config import settings

logger = logging.getLogger("optiroute.providers.ollama")

class OllamaProvider(BaseLLMProvider):
    def __init__(self):
        self.mock_fallback = MockLLMProvider()
        self.base_url = (settings.OLLAMA_BASE_URL or "http://localhost:11434").rstrip('/')

    async def generate_response(self, prompt: str, model_name: str, **kwargs) -> Dict[str, Any]:
        start_time = time.time()
        target_model = model_name if model_name != "ollama-local" else "llama3:8b"
        
        try:
            async with httpx.AsyncClient(timeout=settings.PROVIDER_TIMEOUT_SECONDS) as client:
                res = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": target_model,
                        "prompt": prompt,
                        "stream": False
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    latency = (time.time() - start_time) * 1000
                    content = data.get("response", "")
                    eval_count = data.get("eval_count", max(1, len(content.split()) * 2))
                    prompt_eval_count = data.get("prompt_eval_count", max(1, len(prompt.split()) * 2))
                    return {
                        "response_text": content,
                        "input_tokens": prompt_eval_count,
                        "output_tokens": eval_count,
                        "latency_ms": round(latency, 2),
                        "provider": "ollama",
                        "model": target_model,
                        "is_mock": False
                    }
                else:
                    raise ProviderUnavailableError(f"Ollama returned HTTP {res.status_code}: {res.text}")
        except httpx.TimeoutException as e:
            logger.warning(f"Ollama connection timed out: {e}")
            if settings.ALLOW_MOCK_FALLBACK:
                res = await self.mock_fallback.generate_response(prompt, model_name, **kwargs)
                res["provider"] = "mock (fallback: ollama timeout)"
                res["is_mock"] = True
                res["is_fallback"] = True
                return res
            raise ProviderTimeoutError(f"Ollama request timed out after {settings.PROVIDER_TIMEOUT_SECONDS}s")
        except Exception as e:
            logger.warning(f"Ollama connection unavailable ({e}).")
            if settings.ALLOW_MOCK_FALLBACK:
                res = await self.mock_fallback.generate_response(prompt, model_name, **kwargs)
                res["provider"] = "mock (fallback: ollama unavailable)"
                res["is_mock"] = True
                res["is_fallback"] = True
                res["fallback_reason"] = str(e)
                return res
            raise ProviderUnavailableError(f"Ollama server unavailable at {self.base_url}: {e}")

    async def health_check(self) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(f"{self.base_url}/api/tags")
                if res.status_code == 200:
                    models = [m.get("name") for m in res.json().get("models", [])]
                    return {
                        "provider": "ollama",
                        "status": "healthy",
                        "available": True,
                        "installed_models": models
                    }
        except Exception as e:
            pass

        return {
            "provider": "ollama",
            "status": "unreachable",
            "available": False,
            "message": f"Could not reach Ollama at {self.base_url}"
        }
