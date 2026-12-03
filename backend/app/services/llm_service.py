import asyncio
import logging
from typing import Dict, Any, Optional
from app.providers.openai_provider import OpenAIProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.groq_provider import GroqProvider
from app.providers.grok_provider import GrokProvider
from app.providers.openrouter_provider import OpenRouterProvider
from app.providers.gemini_provider import GeminiProvider
from app.providers.cloudflare_provider import CloudflareProvider
from app.providers.mock_provider import MockLLMProvider
from app.core.config import settings

logger = logging.getLogger("optiroute.llm_service")


class LLMExecutionService:
    def __init__(self):
        self.openai_provider = OpenAIProvider()
        self.ollama_provider = OllamaProvider()
        self.groq_provider = GroqProvider()
        self.grok_provider = GrokProvider()
        self.openrouter_provider = OpenRouterProvider()
        self.gemini_provider = GeminiProvider()
        self.cloudflare_provider = CloudflareProvider()
        self.mock_provider = MockLLMProvider()

        self._provider_map = {
            "openai": self.openai_provider,
            "ollama": self.ollama_provider,
            "groq": self.groq_provider,
            "grok": self.grok_provider,
            "xai": self.grok_provider,
            "openrouter": self.openrouter_provider,
            "gemini": self.gemini_provider,
            "cloudflare": self.cloudflare_provider,
            "mock": self.mock_provider,
        }

    def _resolve_provider_key(self, model_name: str, provider_hint: Optional[str] = None) -> str:
        if provider_hint and provider_hint.lower() in self._provider_map:
            return provider_hint.lower()

        lower_model = model_name.lower()
        if lower_model.endswith(":free") or lower_model in [m.lower() for m in settings.openrouter_models]:
            return "openrouter"
        if lower_model.startswith("@cf/") or lower_model in [m.lower() for m in settings.cloudflare_models]:
            return "cloudflare"
        if "gemini" in lower_model and not lower_model.startswith("google/"):
            return "gemini"
        if "grok" in lower_model or "xai" in lower_model:
            return "grok"
        if "groq" in lower_model or "gpt-oss" in lower_model or "qwen" in lower_model:
            return "groq"
        if "gpt-3.5" in lower_model or "gpt-4" in lower_model or "openai" in lower_model:
            return "openai"
        if "llama" in lower_model or "ollama" in lower_model:
            return "ollama"
        return "mock"

    async def generate(
        self,
        prompt: str,
        model_name: str,
        provider: Optional[str] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        provider_key = self._resolve_provider_key(model_name, provider)
        target_provider = self._provider_map.get(provider_key, self.mock_provider)
        return await target_provider.generate_response(prompt, model_name, **kwargs)

    async def check_all_providers(self) -> Dict[str, Any]:
        names = ["groq", "grok", "openrouter", "gemini", "cloudflare", "openai", "ollama", "mock"]
        providers = [
            self.groq_provider,
            self.grok_provider,
            self.openrouter_provider,
            self.gemini_provider,
            self.cloudflare_provider,
            self.openai_provider,
            self.ollama_provider,
            self.mock_provider,
        ]
        results = await asyncio.gather(*(p.health_check() for p in providers), return_exceptions=True)
        out: Dict[str, Any] = {}
        for name, res in zip(names, results):
            if isinstance(res, Exception):
                out[name] = {
                    "provider": name,
                    "status": "unreachable",
                    "available": False,
                    "error": str(res)[:150],
                }
            else:
                out[name] = res
        return out

    def reinit_providers(self):
        self.__init__()


llm_execution_service = LLMExecutionService()
