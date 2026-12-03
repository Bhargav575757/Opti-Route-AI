import logging
import socket
from urllib.parse import urlparse
from typing import Dict, Any, Optional, List
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.circuit_breaker import circuit_breaker
from app.models.llm_model import LLMModel

logger = logging.getLogger("optiroute.router")

DEFAULT_MODEL_REGISTRY = [
    {
        "name": "mock-fast",
        "display_name": "Mock Fast Engine",
        "provider": "mock",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0001,
        "cost_per_1k_output": 0.0002,
        "avg_latency_ms": 150.0,
        "capability_score": 72.0,
        "is_active": True
    },
    {
        "name": "mock-balanced",
        "display_name": "Mock Balanced Engine",
        "provider": "mock",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0005,
        "cost_per_1k_output": 0.0010,
        "avg_latency_ms": 350.0,
        "capability_score": 88.0,
        "is_active": True
    },
    {
        "name": "mock-advanced",
        "display_name": "Mock Advanced Flagship",
        "provider": "mock",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0020,
        "cost_per_1k_output": 0.0060,
        "avg_latency_ms": 600.0,
        "capability_score": 96.0,
        "is_active": True
    },
    {
        "name": "gpt-3.5-turbo",
        "display_name": "OpenAI GPT-3.5 Turbo",
        "provider": "openai",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0015,
        "cost_per_1k_output": 0.0020,
        "avg_latency_ms": 350.0,
        "capability_score": 75.0,
        "is_active": True
    },
    {
        "name": "gpt-4o-mini",
        "display_name": "OpenAI GPT-4o Mini",
        "provider": "openai",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.00015,
        "cost_per_1k_output": 0.0006,
        "avg_latency_ms": 450.0,
        "capability_score": 88.0,
        "is_active": True
    },
    {
        "name": "gpt-4o",
        "display_name": "OpenAI GPT-4o Flagship",
        "provider": "openai",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0050,
        "cost_per_1k_output": 0.0150,
        "avg_latency_ms": 900.0,
        "capability_score": 98.0,
        "is_active": True
    },
    {
        "name": "openai/gpt-oss-20b",
        "display_name": "Groq/Grok Fast OSS 20B",
        "provider": "groq",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0001,
        "cost_per_1k_output": 0.0002,
        "avg_latency_ms": 220.0,
        "capability_score": 78.0,
        "is_active": True
    },
    {
        "name": "qwen/qwen3.8-27b",
        "display_name": "Groq/Grok Qwen 27B",
        "provider": "groq",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0002,
        "cost_per_1k_output": 0.0005,
        "avg_latency_ms": 400.0,
        "capability_score": 89.0,
        "is_active": True
    },
    {
        "name": "openai/gpt-oss-120b",
        "display_name": "Groq/Grok Flagship OSS 120B",
        "provider": "groq",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0005,
        "cost_per_1k_output": 0.0015,
        "avg_latency_ms": 750.0,
        "capability_score": 97.0,
        "is_active": True
    },
    {
        "name": "grok-3-mini",
        "display_name": "xAI Grok 3 Mini",
        "provider": "grok",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0003,
        "cost_per_1k_output": 0.0005,
        "avg_latency_ms": 400.0,
        "capability_score": 84.0,
        "is_active": True
    },
    {
        "name": "grok-3",
        "display_name": "xAI Grok 3 Flagship",
        "provider": "grok",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0030,
        "cost_per_1k_output": 0.0150,
        "avg_latency_ms": 800.0,
        "capability_score": 96.0,
        "is_active": True
    },
    {
        "name": "llama3:8b",
        "display_name": "Ollama Llama 3 8B (Local)",
        "provider": "ollama",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0000,
        "cost_per_1k_output": 0.0000,
        "avg_latency_ms": 650.0,
        "capability_score": 85.0,
        "is_active": True
    },
    {
        "name": "liquid/lfm-3-1.7b:free",
        "display_name": "OpenRouter Liquid LFM 1.7B (Free)",
        "provider": "openrouter",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 740.0,
        "capability_score": 76.0,
        "is_active": True
    },
    {
        "name": "nvidia/nemotron-3.5-lightning:free",
        "display_name": "OpenRouter Nemotron 3.5 Lightning (Free)",
        "provider": "openrouter",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 940.0,
        "capability_score": 80.0,
        "is_active": True
    },
    {
        "name": "google/gemma-4-26b-a4b-it:free",
        "display_name": "OpenRouter Gemma 4 26B (Free)",
        "provider": "openrouter",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 1800.0,
        "capability_score": 89.0,
        "is_active": True
    },
    {
        "name": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "display_name": "OpenRouter Nemotron 3 Ultra 550B (Free)",
        "provider": "openrouter",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 2200.0,
        "capability_score": 96.0,
        "is_active": True
    },
    {
        "name": "gemma-4-26b-a4b-it",
        "display_name": "Google Gemini Gemma 4 26B",
        "provider": "gemini",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 1500.0,
        "capability_score": 90.0,
        "is_active": True
    },
    {
        "name": "@cf/openai/gpt-oss-20b",
        "display_name": "Cloudflare Workers AI GPT-OSS 20B",
        "provider": "cloudflare",
        "tier": "SIMPLE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 1900.0,
        "capability_score": 78.0,
        "is_active": True
    },
    {
        "name": "@cf/mistralai/mistral-small-3.1-24b-instruct",
        "display_name": "Cloudflare Workers AI Mistral Small 24B",
        "provider": "cloudflare",
        "tier": "MODERATE",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 2200.0,
        "capability_score": 88.0,
        "is_active": True
    },
    {
        "name": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        "display_name": "Cloudflare Workers AI Llama 3.3 70B",
        "provider": "cloudflare",
        "tier": "COMPLEX",
        "cost_per_1k_input": 0.0,
        "cost_per_1k_output": 0.0,
        "avg_latency_ms": 2500.0,
        "capability_score": 93.0,
        "is_active": True
    }
]

USD_TO_INR = 83.50

class LLMRouterService:
    def _is_provider_available(self, provider: str) -> bool:
        if provider == "mock":
            return bool(settings.ALLOW_MOCK_FALLBACK)
        if provider == "openai":
            return bool(settings.OPENAI_API_KEY and len(settings.OPENAI_API_KEY.strip()) > 5)
        if provider == "groq":
            key = settings.GROQ_API_KEY
            return bool(key and len(key.strip()) > 5 and not key.startswith("your_"))
        if provider in ("grok", "xai"):
            key = settings.xai_api_key
            return bool(key and len(key.strip()) > 5 and not key.startswith("your_"))
        if provider == "openrouter":
            return bool(settings.OPENROUTER_API_KEY and len(settings.OPENROUTER_API_KEY.strip()) > 10)
        if provider == "gemini":
            return bool(settings.GEMINI_API_KEY and len(settings.GEMINI_API_KEY.strip()) > 10)
        if provider == "cloudflare":
            return bool(
                settings.CLOUDFLARE_API_TOKEN
                and settings.CLOUDFLARE_ACCOUNT_ID
                and len(settings.CLOUDFLARE_API_TOKEN.strip()) > 10
                and len(settings.CLOUDFLARE_ACCOUNT_ID.strip()) > 10
            )
        if provider == "ollama":
            if not settings.OLLAMA_BASE_URL:
                return False
            try:
                parsed = urlparse(settings.OLLAMA_BASE_URL)
                host = parsed.hostname or "localhost"
                port = parsed.port or 11434
                with socket.create_connection((host, port), timeout=0.3):
                    return True
            except OSError:
                return False
        return False

    def _get_active_models(self, db: Optional[Session] = None) -> List[Dict[str, Any]]:
        if db:
            try:
                db_models = db.query(LLMModel).filter(LLMModel.is_active == True).all()
                if db_models:
                    return [
                        {
                            "name": m.name,
                            "display_name": m.display_name,
                            "provider": m.provider,
                            "tier": m.tier,
                            "cost_per_1k_input": m.cost_per_1k_input,
                            "cost_per_1k_output": m.cost_per_1k_output,
                            "avg_latency_ms": m.avg_latency_ms,
                            "capability_score": m.capability_score,
                            "is_active": m.is_active
                        }
                        for m in db_models
                    ]
            except Exception as e:
                logger.warning(f"Could not load active models from DB: {e}")
        return [m for m in DEFAULT_MODEL_REGISTRY if m["is_active"]]

    def _is_free_model(self, m: Dict[str, Any]) -> bool:
        return (
            (m.get("cost_per_1k_input", 0.0) == 0.0 and m.get("cost_per_1k_output", 0.0) == 0.0)
            or str(m.get("name", "")).endswith(":free")
        )

    def route(
        self, 
        complexity: str, 
        preferred_model: Optional[str] = None, 
        strategy: Optional[str] = None,
        nlp_features: Optional[Dict[str, Any]] = None,
        confidence: Optional[float] = None,
        db: Optional[Session] = None,
        free_only: Optional[bool] = None
    ) -> Dict[str, Any]:
        chosen_strategy = strategy or settings.ROUTING_STRATEGY or "cost_optimized"
        enforce_free = settings.FREE_ONLY_MODE if free_only is None else bool(free_only)
        active_models = self._get_active_models(db)

        if enforce_free:
            free_models = [m for m in active_models if self._is_free_model(m) and m["provider"] != "mock"]
            if free_models:
                active_models = free_models
        
        # Check user explicit preference first
        if preferred_model:
            matched = next((m for m in active_models if m["name"] == preferred_model), None)
            if matched:
                cost = round((matched["cost_per_1k_input"] + matched["cost_per_1k_output"]) / 2, 6)
                return {
                    "complexity": complexity,
                    "selected_model": matched["name"],
                    "provider": matched["provider"],
                    "routing_strategy": chosen_strategy,
                    "routing_reason": f"Manual override: user explicitly selected model '{preferred_model}'.",
                    "estimated_cost": cost,
                    "estimated_cost_inr": round(cost * USD_TO_INR, 4),
                    "expected_latency_ms": matched["avg_latency_ms"],
                    "capability_score": matched["capability_score"],
                    "fallback_candidates": [
                        {"model": m["name"], "provider": m["provider"]}
                        for m in active_models
                        if m["name"] != matched["name"] and m["provider"] != "mock" and self._is_provider_available(m["provider"])
                    ][:4]
                }

        # Filter candidate models by tier-appropriate capability range
        # SIMPLE -> prefer lightweight SIMPLE models (<=84 capability)
        # MODERATE -> prefer medium-capability models (82-92 capability)
        # COMPLEX -> prefer high-capability flagship models (>=92 capability)
        if complexity == "SIMPLE":
            tier_candidates = [m for m in active_models if m.get("tier") == "SIMPLE" or m["capability_score"] <= 84.0]
        elif complexity == "MODERATE":
            tier_candidates = [m for m in active_models if m.get("tier") == "MODERATE" or (82.0 <= m["capability_score"] <= 92.0)]
        else:  # COMPLEX
            tier_candidates = [m for m in active_models if m["capability_score"] >= 92.0]

        candidates = tier_candidates if tier_candidates else active_models

        # Filter candidates by available providers (prefer real configured providers over mock)
        available_candidates = [m for m in candidates if self._is_provider_available(m["provider"])]
        real_candidates = [m for m in available_candidates if m["provider"] != "mock"]
        if real_candidates:
            # Prefer healthy providers (circuit not OPEN); keep all real_candidates as fallback if all open
            healthy_candidates = [m for m in real_candidates if not circuit_breaker.is_open_sync(m["provider"])]
            available_candidates = healthy_candidates if healthy_candidates else real_candidates
        elif not available_candidates:
            # If no real providers available, use mock models capable of the task
            available_candidates = [m for m in candidates if m["provider"] == "mock"] or candidates

        # Apply functional routing strategy
        if chosen_strategy == "cost_optimized":
            # Sort by total token cost ascending, then latency ascending
            available_candidates.sort(
                key=lambda m: (m["cost_per_1k_input"] + m["cost_per_1k_output"], m["avg_latency_ms"])
            )
            selected = available_candidates[0]
            reason_strat = f"Cost-Optimized Strategy: selected lowest-cost active model meeting {complexity} tier."
            
        elif chosen_strategy == "performance_first":
            # Sort by capability descending, then latency ascending, then cost
            available_candidates.sort(
                key=lambda m: (-m["capability_score"], m["avg_latency_ms"], m["cost_per_1k_input"])
            )
            selected = available_candidates[0]
            reason_strat = f"Performance-First Strategy: prioritized maximum capability score ({selected['capability_score']}) and minimal latency."

        else:  # balanced
            # Sort by quality-to-cost ratio
            def score_model(m):
                cost = (m["cost_per_1k_input"] + m["cost_per_1k_output"])
                cap = m["capability_score"]
                lat = m["avg_latency_ms"]
                # Higher score is better
                return (cap / 100.0) * 0.5 + (1.0 / (1.0 + cost * 1000)) * 0.3 + (1000.0 / (1000.0 + lat)) * 0.2

            available_candidates.sort(key=score_model, reverse=True)
            selected = available_candidates[0]
            reason_strat = f"Balanced Strategy: optimal equilibrium between accuracy, speed, and cost expenditure."

        cost = round((selected["cost_per_1k_input"] + selected["cost_per_1k_output"]) / 2, 6)
        conf_str = f" ({round(confidence * 100)}% confidence)" if confidence else ""
        
        full_reason = (
            f"Classified prompt complexity as {complexity}{conf_str}. "
            f"{reason_strat} Routed to '{selected['name']}' ({selected['provider'].upper()}) "
            f"with estimated latency ~{selected['avg_latency_ms']}ms."
        )

        return {
            "complexity": complexity,
            "selected_model": selected["name"],
            "provider": selected["provider"],
            "routing_strategy": chosen_strategy,
            "routing_reason": full_reason,
            "estimated_cost": cost,
            "estimated_cost_inr": round(cost * USD_TO_INR, 4),
            "expected_latency_ms": selected["avg_latency_ms"],
            "capability_score": selected["capability_score"],
            "candidate_models": [f"{m['name']} ({m['provider']})" for m in available_candidates[:6]],
            "fallback_candidates": [
                {"model": m["name"], "provider": m["provider"]}
                for m in available_candidates[1:5]
            ]
        }

llm_router_service = LLMRouterService()
