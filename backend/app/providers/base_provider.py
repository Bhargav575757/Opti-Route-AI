from abc import ABC, abstractmethod
from typing import Dict, Any

CLEAN_RESPONSE_SYSTEM_PROMPT = (
    "Provide clear, professional, well-structured, human-readable answers. "
    "Use concise section headings, properly formatted lists and readable tables when useful. "
    "Avoid unnecessary decorative symbols, excessive emojis, and visual clutter. "
    "Preserve technical accuracy, code, formulas, and important details."
)

class ProviderError(Exception):
    """Base exception for LLM provider errors."""
    pass

class ProviderAuthError(ProviderError):
    """Raised when provider authentication / API key is invalid."""
    pass

class ProviderTimeoutError(ProviderError):
    """Raised when provider call times out."""
    pass

class ProviderUnavailableError(ProviderError):
    """Raised when provider endpoint is unreachable or down."""
    pass

class BaseLLMProvider(ABC):
    @abstractmethod
    async def generate_response(self, prompt: str, model_name: str, **kwargs) -> Dict[str, Any]:
        """
        Generates a response for a prompt.
        Returns dict with keys:
            - response_text: str
            - input_tokens: int
            - output_tokens: int
            - latency_ms: float
            - provider: str
            - model: str
            - is_mock: bool
        """
        pass

    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """
        Returns provider health status dictionary.
        """
        pass
