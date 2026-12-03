import time
import asyncio
from typing import Dict, Any
from app.providers.base_provider import BaseLLMProvider

class MockLLMProvider(BaseLLMProvider):
    async def generate_response(self, prompt: str, model_name: str, **kwargs) -> Dict[str, Any]:
        start_time = time.time()
        
        # Fast simulated latency for tests/local mock
        simulated_delay = kwargs.get("simulated_delay", 0.05)
        if simulated_delay > 0:
            await asyncio.sleep(simulated_delay)
            
        lower_prompt = prompt.lower()
        
        if "machine learning" in lower_prompt:
            content = (
                "Machine Learning (ML) is a branch of Artificial Intelligence (AI) focused on building applications "
                "that learn from data and improve their accuracy over time without being explicitly programmed. "
                "\n\nKey Concepts:\n"
                "1. Supervised Learning: Training on labeled data (e.g., classification, regression).\n"
                "2. Unsupervised Learning: Finding patterns in unlabeled data (e.g., clustering).\n"
                "3. Reinforcement Learning: Learning through trial and error using rewards and penalties.\n\n"
                "OptiRoute AI utilizes ML complexity classification to optimize routing costs."
            )
        elif "python" in lower_prompt or "code" in lower_prompt or "function" in lower_prompt or "sort" in lower_prompt:
            content = (
                "Here is an efficient implementation in Python:\n\n"
                "```python\n"
                "def optimize_routing(prompt_complexity: str, cost_budget: float):\n"
                "    \"\"\"Determines optimal LLM target model based on complexity.\"\"\"\n"
                "    if prompt_complexity == 'SIMPLE':\n"
                "        return 'gpt-3.5-turbo'\n"
                "    elif prompt_complexity == 'MODERATE':\n"
                "        return 'gpt-4o-mini'\n"
                "    else:\n"
                "        return 'gpt-4o'\n"
                "```\n\n"
                "This function ensures cost efficiency while preserving high output quality."
            )
        elif "capital" in lower_prompt or "who is" in lower_prompt or "what is" in lower_prompt:
            content = (
                f"Direct Response to prompt: '{prompt}'\n\n"
                "This request requires straightforward factual knowledge. "
                "Paris is the capital of France. Provided by OptiRoute AI automated fast-tier routing engine."
            )
        else:
            content = (
                f"Comprehensive response generated for your prompt: '{prompt}'.\n\n"
                "OptiRoute AI successfully evaluated your request complexity and dispatched it to the optimal model "
                f"('{model_name}'). The response fulfills all structural and contextual requirements."
            )
            
        latency = (time.time() - start_time) * 1000
        input_tokens = max(1, len(prompt.split()) * 2)
        output_tokens = max(1, len(content.split()) * 2)
        
        return {
            "response_text": content,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "latency_ms": round(latency, 2),
            "provider": "mock",
            "model": model_name,
            "is_mock": True
        }

    async def health_check(self) -> Dict[str, Any]:
        return {
            "provider": "mock",
            "status": "healthy",
            "available": True,
            "latency_ms": 1.0
        }
