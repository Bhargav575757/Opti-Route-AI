from typing import Dict, Any, Optional, List
from app.core.config import settings

# Actual provider rates per 1,000 tokens in USD
MODEL_PRICING: Dict[str, Dict[str, float]] = {
    "gpt-3.5-turbo": {"input": 0.0015, "output": 0.0020},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-4o": {"input": 0.0050, "output": 0.0150},
    "llama3:8b": {"input": 0.0000, "output": 0.0000},
    # Groq / Grok LLMs
    "openai/gpt-oss-20b": {"input": 0.0001, "output": 0.0002},
    "qwen/qwen3.8-27b": {"input": 0.0002, "output": 0.0005},
    "openai/gpt-oss-120b": {"input": 0.0005, "output": 0.0015},
    "groq": {"input": 0.0002, "output": 0.0005},
    # xAI Grok LLMs
    "grok": {"input": 0.0003, "output": 0.0005},
    "grok-3-mini": {"input": 0.0003, "output": 0.0005},
    "grok-3-fast": {"input": 0.0050, "output": 0.0250},
    "grok-3": {"input": 0.0030, "output": 0.0150},
    "grok-2-latest": {"input": 0.0020, "output": 0.0100},
    # OpenRouter (:free models — verified zero pricing)
    "nvidia/nemotron-3-ultra-550b-a55b:free": {"input": 0.0, "output": 0.0},
    "nvidia/nemotron-3.5-lightning:free": {"input": 0.0, "output": 0.0},
    "google/gemma-4-26b-a4b-it:free": {"input": 0.0, "output": 0.0},
    "liquid/lfm-3-1.7b:free": {"input": 0.0, "output": 0.0},
    # Google Gemini (free tier)
    "gemma-4-26b-a4b-it": {"input": 0.0, "output": 0.0},
    "gemini-flash-latest": {"input": 0.0, "output": 0.0},
    # Cloudflare Workers AI (free tier)
    "@cf/openai/gpt-oss-20b": {"input": 0.0, "output": 0.0},
    "@cf/mistralai/mistral-small-3.1-24b-instruct": {"input": 0.0, "output": 0.0},
    "@cf/meta/llama-3.3-70b-instruct-fp8-fast": {"input": 0.0, "output": 0.0},
    # Mock models
    "mock-fast": {"input": 0.0001, "output": 0.0002},
    "mock-balanced": {"input": 0.0005, "output": 0.0010},
    "mock-advanced": {"input": 0.0050, "output": 0.0150},
}

# Official Benchmark Paid Model Reference Pricing (USD per 1,000,000 tokens)
BENCHMARK_MODEL_PRICING_USD_PER_1M: Dict[str, Dict[str, Any]] = {
    # SIMPLE tier (Budget-friendly paid models)
    "gpt-4.1-mini": {
        "display_name": "GPT-4.1 mini",
        "provider_name": "OpenAI",
        "input_per_1m_usd": 0.40,
        "output_per_1m_usd": 1.60,
    },
    "claude-haiku-4.5": {
        "display_name": "Claude Haiku 4.5",
        "provider_name": "Anthropic",
        "input_per_1m_usd": 1.00,
        "output_per_1m_usd": 5.00,
    },
    "gemini-2.5-flash": {
        "display_name": "Gemini 2.5 Flash",
        "provider_name": "Google",
        "input_per_1m_usd": 0.30,
        "output_per_1m_usd": 2.50,
    },
    # MODERATE & COMPLEX tier models
    "gpt-4.1": {
        "display_name": "GPT-4.1",
        "provider_name": "OpenAI",
        "input_per_1m_usd": 2.00,
        "output_per_1m_usd": 8.00,
    },
    "claude-sonnet-4.6": {
        "display_name": "Claude Sonnet 4.6",
        "provider_name": "Anthropic",
        "input_per_1m_usd": 3.00,
        "output_per_1m_usd": 15.00,
    },
    "claude-opus-4.6": {
        "display_name": "Claude Opus 4.6",
        "provider_name": "Anthropic",
        "input_per_1m_usd": 5.00,
        "output_per_1m_usd": 25.00,
    },
    "gemini-2.5-pro": {
        "display_name": "Gemini 2.5 Pro",
        "provider_name": "Google",
        "input_per_1m_usd": 1.25,
        "output_per_1m_usd": 10.00,
    },
    # Legacy reference kept for historical compatibility
    "gpt-4o": {
        "display_name": "GPT-4o",
        "provider_name": "OpenAI",
        "input_per_1m_usd": 2.50,
        "output_per_1m_usd": 10.00,
    },
}

# Complexity -> Selected Benchmark Model IDs
COMPLEXITY_BENCHMARK_MODELS: Dict[str, List[str]] = {
    "SIMPLE": ["gpt-4.1-mini", "claude-haiku-4.5", "gemini-2.5-flash"],
    "MODERATE": ["gpt-4.1", "claude-sonnet-4.6", "gemini-2.5-pro"],
    "COMPLEX": ["gpt-4.1", "claude-opus-4.6", "gemini-2.5-pro"],
}

DEFAULT_TOP_TIER_COST = {"input": 0.0050, "output": 0.0150}
USD_TO_INR_RATE = settings.USD_TO_INR_RATE


class CostTrackerService:
    def get_exchange_rate(self, exchange_rate: Optional[float] = None) -> float:
        rate = exchange_rate if exchange_rate is not None else settings.USD_TO_INR_RATE
        return float(rate)

    def get_model_pricing(self, model_name: str) -> Optional[Dict[str, float]]:
        return MODEL_PRICING.get((model_name or "").lower())

    def get_benchmark_models_for_complexity(self, complexity: str) -> List[str]:
        tier = (complexity or "MODERATE").upper()
        return COMPLEXITY_BENCHMARK_MODELS.get(tier, COMPLEXITY_BENCHMARK_MODELS["MODERATE"])

    def get_benchmark_rates_inr(self, exchange_rate: Optional[float] = None) -> Dict[str, Dict[str, Any]]:
        rate = self.get_exchange_rate(exchange_rate)
        out: Dict[str, Dict[str, Any]] = {}
        for key, spec in BENCHMARK_MODEL_PRICING_USD_PER_1M.items():
            out[key] = {
                "display_name": spec["display_name"],
                "provider_name": spec["provider_name"],
                "input_per_1m_inr": round(spec["input_per_1m_usd"] * rate, 4),
                "output_per_1m_inr": round(spec["output_per_1m_usd"] * rate, 4),
            }
        return out

    def calculate_benchmark_for_model(
        self,
        benchmark_key: str,
        input_tokens: int,
        output_tokens: int,
        exchange_rate: Optional[float] = None,
    ) -> Optional[Dict[str, Any]]:
        spec = BENCHMARK_MODEL_PRICING_USD_PER_1M.get((benchmark_key or "").lower())
        if spec is None:
            return None
        if input_tokens <= 0 and output_tokens <= 0:
            return None

        rate = self.get_exchange_rate(exchange_rate)
        inr_input_price_per_1m = spec["input_per_1m_usd"] * rate
        inr_output_price_per_1m = spec["output_per_1m_usd"] * rate

        inr_input_cost = (input_tokens * inr_input_price_per_1m) / 1_000_000.0
        inr_output_cost = (output_tokens * inr_output_price_per_1m) / 1_000_000.0
        inr_equivalent_cost = inr_input_cost + inr_output_cost

        return {
            "model_key": benchmark_key,
            "display_name": spec["display_name"],
            "provider_name": spec["provider_name"],
            "inr_input_cost": round(inr_input_cost, 6),
            "inr_output_cost": round(inr_output_cost, 6),
            "equivalent_cost_inr": round(inr_equivalent_cost, 6),
            "input_per_1m_inr": round(inr_input_price_per_1m, 4),
            "output_per_1m_inr": round(inr_output_price_per_1m, 4),
        }

    def calculate_benchmarks(
        self,
        input_tokens: int,
        output_tokens: int,
        actual_cost_inr: Optional[float],
        actual_cost_status: str,
        complexity: str = "MODERATE",
        exchange_rate: Optional[float] = None,
        pricing_version: Optional[str] = None,
        is_cached: bool = False,
    ) -> Dict[str, Any]:
        rate = self.get_exchange_rate(exchange_rate)
        version = pricing_version or settings.BENCHMARK_PRICING_VERSION
        tier = (complexity or "MODERATE").upper()
        selected_ids = self.get_benchmark_models_for_complexity(tier)
        has_usage = input_tokens > 0 or output_tokens > 0
        actual_known = actual_cost_status in ("verified_free", "verified_paid") and actual_cost_inr is not None

        if not has_usage:
            return {
                "currency_code": "INR",
                "detected_complexity": tier,
                "benchmark_models": selected_ids,
                "benchmarks": [],
                "exchange_rate_used": rate,
                "exchange_rate_updated_at": settings.EXCHANGE_RATE_UPDATED_AT,
                "pricing_version": version,
                "benchmarks_available": False,
                "is_cached_comparison": is_cached,
                "actual_cost_inr": round(float(actual_cost_inr), 6) if actual_known else None,
                "actual_cost_status": actual_cost_status,
                "gpt4o_equivalent_inr": None,
                "claude_sonnet_equivalent_inr": None,
                "claude_haiku_equivalent_inr": None,
                "estimated_savings_vs_gpt4o_inr": None,
                "estimated_savings_vs_sonnet_inr": None,
                "estimated_savings_vs_haiku_inr": None,
            }

        benchmarks_list: List[Dict[str, Any]] = []
        for mid in selected_ids:
            calc = self.calculate_benchmark_for_model(mid, input_tokens, output_tokens, rate)
            if calc:
                eq = calc["equivalent_cost_inr"]
                sav = round(eq - float(actual_cost_inr), 6) if actual_known else None
                calc["estimated_savings_inr"] = sav
                benchmarks_list.append(calc)

        # Populate legacy named fields only when those models are in this tier (or None)
        by_key = {b["model_key"]: b for b in benchmarks_list}
        legacy_gpt4o = by_key.get("gpt-4o", {}).get("equivalent_cost_inr")
        legacy_sonnet = by_key.get("claude-sonnet-4.6", {}).get("equivalent_cost_inr")
        legacy_haiku = by_key.get("claude-haiku-4.5", {}).get("equivalent_cost_inr")

        return {
            "currency_code": "INR",
            "detected_complexity": tier,
            "benchmark_models": selected_ids,
            "benchmarks": benchmarks_list,
            "exchange_rate_used": rate,
            "exchange_rate_updated_at": settings.EXCHANGE_RATE_UPDATED_AT,
            "pricing_version": version,
            "benchmarks_available": True,
            "is_cached_comparison": is_cached,
            "actual_cost_inr": round(float(actual_cost_inr), 6) if actual_known else None,
            "actual_cost_status": actual_cost_status,
            # Legacy compatibility fields
            "gpt4o_equivalent_inr": legacy_gpt4o,
            "claude_sonnet_equivalent_inr": legacy_sonnet,
            "claude_haiku_equivalent_inr": legacy_haiku,
            "estimated_savings_vs_gpt4o_inr": round(legacy_gpt4o - float(actual_cost_inr), 6) if (actual_known and legacy_gpt4o is not None) else None,
            "estimated_savings_vs_sonnet_inr": round(legacy_sonnet - float(actual_cost_inr), 6) if (actual_known and legacy_sonnet is not None) else None,
            "estimated_savings_vs_haiku_inr": round(legacy_haiku - float(actual_cost_inr), 6) if (actual_known and legacy_haiku is not None) else None,
        }

    def calculate_cost(
        self,
        model_name: str,
        input_tokens: int,
        output_tokens: int,
        usage_available: Optional[bool] = None,
        exchange_rate: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Calculates exact provider API cost using recorded token usage and configurable INR exchange rate.
        Never fabricates verified zero cost if pricing is unknown or token usage is missing.
        """
        rate = self.get_exchange_rate(exchange_rate)
        rates = self.get_model_pricing(model_name)
        has_usage = (input_tokens > 0 or output_tokens > 0) if usage_available is None else bool(usage_available)

        if rates is None:
            return {
                "cost": 0.0,
                "cost_usd": 0.0,
                "cost_inr": 0.0,
                "baseline_cost": 0.0,
                "cost_saved": 0.0,
                "cost_saved_usd": 0.0,
                "cost_saved_inr": 0.0,
                "cost_status": "pricing_unavailable",
                "cost_display": "Cost unavailable",
                "model_pricing": None,
                "exchange_rate_used": rate,
                "currency_code": "INR",
            }

        if not has_usage:
            return {
                "cost": 0.0,
                "cost_usd": 0.0,
                "cost_inr": 0.0,
                "baseline_cost": 0.0,
                "cost_saved": 0.0,
                "cost_saved_usd": 0.0,
                "cost_saved_inr": 0.0,
                "cost_status": "usage_unavailable",
                "cost_display": "Cost unavailable",
                "model_pricing": {
                    "input_per_1k_inr": round(rates["input"] * rate, 6),
                    "output_per_1k_inr": round(rates["output"] * rate, 6),
                },
                "exchange_rate_used": rate,
                "currency_code": "INR",
            }

        input_cost = (input_tokens / 1000.0) * rates["input"]
        output_cost = (output_tokens / 1000.0) * rates["output"]
        actual_cost_usd = input_cost + output_cost

        baseline_input_cost = (input_tokens / 1000.0) * DEFAULT_TOP_TIER_COST["input"]
        baseline_output_cost = (output_tokens / 1000.0) * DEFAULT_TOP_TIER_COST["output"]
        baseline_cost_usd = baseline_input_cost + baseline_output_cost

        cost_saved_usd = max(0.0, baseline_cost_usd - actual_cost_usd)
        actual_cost_inr = actual_cost_usd * rate
        cost_saved_inr = cost_saved_usd * rate

        is_free = rates["input"] == 0.0 and rates["output"] == 0.0
        cost_status = "verified_free" if is_free else "verified_paid"
        if is_free:
            cost_display = "₹0.00 (Free)"
        elif actual_cost_inr < 0.01:
            cost_display = f"₹{actual_cost_inr:.4f}"
        else:
            cost_display = f"₹{actual_cost_inr:.2f}"

        return {
            "cost": round(actual_cost_usd, 6),
            "cost_usd": round(actual_cost_usd, 6),
            "cost_inr": round(actual_cost_inr, 6),
            "baseline_cost": round(baseline_cost_usd, 6),
            "cost_saved": round(cost_saved_usd, 6),
            "cost_saved_usd": round(cost_saved_usd, 6),
            "cost_saved_inr": round(cost_saved_inr, 6),
            "cost_status": cost_status,
            "cost_display": cost_display,
            "model_pricing": {
                "input_per_1k_inr": round(rates["input"] * rate, 6),
                "output_per_1k_inr": round(rates["output"] * rate, 6),
            },
            "exchange_rate_used": rate,
            "currency_code": "INR",
        }


cost_tracker_service = CostTrackerService()
