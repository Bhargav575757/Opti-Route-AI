import logging
from typing import Tuple, List, Optional
from app.core.config import settings

logger = logging.getLogger("optiroute.escalation")

ESCALATION_LADDERS = {
    # Provider-aware ladders
    "mock": ["mock-fast", "mock-balanced", "mock-advanced"],
    "openai": ["gpt-3.5-turbo", "gpt-4o-mini", "gpt-4o"],
    "groq": ["openai/gpt-oss-20b", "qwen/qwen3.8-27b", "openai/gpt-oss-120b"],
    "ollama": ["llama3:8b", "qwen/qwen3.8-27b", "gpt-4o"]
}

ESCALATION_MAP = {
    "mock-fast": "mock-balanced",
    "mock-balanced": "mock-advanced",
    "gpt-3.5-turbo": "gpt-4o-mini",
    "gpt-4o-mini": "gpt-4o",
    "openai/gpt-oss-20b": "qwen/qwen3.8-27b",
    "qwen/qwen3.8-27b": "openai/gpt-oss-120b",
    "llama3:8b": "gpt-4o-mini",
    "liquid/lfm-3-1.7b:free": "nvidia/nemotron-3.5-lightning:free",
    "nvidia/nemotron-3.5-lightning:free": "google/gemma-4-26b-a4b-it:free",
    "google/gemma-4-26b-a4b-it:free": "nvidia/nemotron-3-ultra-550b-a55b:free",
    "@cf/openai/gpt-oss-20b": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
    "gemma-4-26b-a4b-it": "nvidia/nemotron-3-ultra-550b-a55b:free",
}

class EscalationService:
    def determine_escalation(
        self, 
        current_model: str, 
        current_escalation_count: int, 
        max_escalations: Optional[int] = None,
        visited_models: Optional[List[str]] = None
    ) -> Tuple[bool, str, str]:
        max_esc = max_escalations if max_escalations is not None else settings.MAX_ESCALATIONS
        visited = set(visited_models or [])
        visited.add(current_model)

        if current_escalation_count >= max_esc:
            return (
                False, 
                current_model, 
                f"Maximum allowed escalation limit ({max_esc}) reached."
            )

        # Determine next model in hierarchy
        next_model = ESCALATION_MAP.get(current_model)

        # Fallback cross-provider mapping if not in map
        if not next_model:
            if "mock" in current_model:
                next_model = "mock-advanced" if current_model != "mock-advanced" else None
            elif ":free" in current_model or current_model.startswith("@cf/"):
                next_model = "nvidia/nemotron-3-ultra-550b-a55b:free" if current_model != "nvidia/nemotron-3-ultra-550b-a55b:free" else None
            elif "groq" in current_model or "oss" in current_model:
                next_model = "openai/gpt-oss-120b" if current_model != "openai/gpt-oss-120b" else None
            elif settings.OPENAI_API_KEY:
                next_model = "gpt-4o" if current_model != "gpt-4o" else None
            else:
                next_model = "nvidia/nemotron-3-ultra-550b-a55b:free" if current_model != "nvidia/nemotron-3-ultra-550b-a55b:free" else None

        # Prevent loop: if next model is same as current or already visited
        if not next_model or next_model == current_model or next_model in visited:
            logger.info(f"Escalation halted: model '{current_model}' has no higher unvisited model.")
            return (
                False, 
                current_model, 
                f"No higher tier model available. Preserving response from '{current_model}'."
            )

        reason = (
            f"Quality verification score below threshold. Auto-escalated "
            f"from '{current_model}' to higher-tier model '{next_model}'."
        )
        return (True, next_model, reason)

escalation_service = EscalationService()
