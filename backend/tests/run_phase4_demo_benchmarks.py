import asyncio
import os
import sys
import json
import time
import httpx

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.core.config import settings

async def run_benchmarks():
    results = {}
    
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver/api/v1") as client:
        
        # 1. Register and get token
        login_res = await client.post("/auth/login", json={
            "email": "qa_admin@example.com",
            "password": "SecurePassword123!"
        })
        if login_res.status_code != 200:
            reg_res = await client.post("/auth/register", json={
                "email": "qa_admin@example.com",
                "full_name": "QA Lead Engineer",
                "password": "SecurePassword123!",
                "role": "admin"
            })
            token = reg_res.json()["access_token"]
        else:
            token = login_res.json()["access_token"]

        headers = {"Authorization": f"Bearer {token}"}

        # ---------------------------------------------------------------------
        # PART 1: The 4 Live Demonstration Prompts
        # ---------------------------------------------------------------------
        demo_prompts = [
            {
                "id": "simple",
                "task_name": "Simple General Question",
                "prompt": "What is the capital of France and what is its population?",
                "strategy": "cost_optimized"
            },
            {
                "id": "code",
                "task_name": "Code Generation Task",
                "prompt": "Write a clean Python function to verify if a given string is a palindrome, ignoring punctuation and spaces, with unit tests.",
                "strategy": "balanced"
            },
            {
                "id": "reasoning",
                "task_name": "Complex Reasoning Task",
                "prompt": "Solve this logic problem step-by-step: If all Bloops are Razzies, and some Razzies are Lairds, and no Lairds are Zips, can we definitively conclude that no Bloops are Zips? Prove your answer using formal syllogistic deductions.",
                "strategy": "performance_first"
            },
            {
                "id": "summarization",
                "task_name": "Text Summarization Task",
                "prompt": "Summarize the architectural advantages of an API Gateway in modern microservice architectures into three clear, high-impact bullet points focusing on security, observability, and traffic routing.",
                "strategy": "balanced"
            }
        ]

        print("\n--- RUNNING 4 LIVE DEMO PROMPTS ---")
        demo_results = []
        for p in demo_prompts:
            res = await client.post("/prompt/process", json={
                "prompt": p["prompt"],
                "routing_strategy": p["strategy"],
                "force_no_cache": True,
                "max_tokens": 300
            }, headers=headers)
            data = res.json()
            data["task_name"] = p["task_name"]
            data["input_prompt"] = p["prompt"]
            data["applied_strategy"] = p["strategy"]
            demo_results.append(data)
            print(f"[{p['task_name']}] Model: {data.get('final_model')} | Provider: {data.get('provider')} | Tokens: {data.get('total_tokens')} | Latency: {data.get('latency_ms')}ms | Cost: ${data.get('cost', 0):.6f}")

        results["demo_prompts"] = demo_results

        # ---------------------------------------------------------------------
        # PART 2: Three Routing Strategies on Identical Complex Prompt
        # ---------------------------------------------------------------------
        print("\n--- RUNNING 3 ROUTING STRATEGIES ON IDENTICAL PROMPT ---")
        strategy_prompt = "Write a complete production-ready Python LRU Cache class with O(1) get and put complexity, double linked list, and thread locks."
        strat_results = {}
        for s in ["cost_optimized", "balanced", "performance_first"]:
            res = await client.post("/routing/test", json={
                "prompt": strategy_prompt,
                "strategy": s
            })
            strat_results[s] = res.json()
            print(f"Strategy [{s}]: Selected Model = {strat_results[s]['selected_model']} ({strat_results[s]['provider']}) | Est Cost = ${strat_results[s]['estimated_cost']:.6f} | Est Latency = {strat_results[s]['expected_latency_ms']}ms")

        results["strategy_comparison"] = strat_results

        # ---------------------------------------------------------------------
        # PART 3: Cache Miss vs Cache Hit Benchmark
        # ---------------------------------------------------------------------
        print("\n--- RUNNING CACHE MISS VS HIT BENCHMARK ---")
        cache_test_prompt = f"Explain the concept of zero-knowledge proofs in two concise sentences. (Nonce: {time.time()})"
        
        # 1. Miss
        t0 = time.time()
        res_miss = await client.post("/prompt/process", json={
            "prompt": cache_test_prompt,
            "routing_strategy": "balanced",
            "force_no_cache": False
        }, headers=headers)
        miss_data = res_miss.json()
        
        # 2. Hit
        t1 = time.time()
        res_hit = await client.post("/prompt/process", json={
            "prompt": cache_test_prompt,
            "routing_strategy": "balanced",
            "force_no_cache": False
        }, headers=headers)
        hit_data = res_hit.json()

        results["cache_benchmark"] = {
            "prompt": cache_test_prompt,
            "miss": {
                "cache_hit": miss_data["cache_hit"],
                "latency_ms": miss_data["latency_ms"],
                "cost_usd": miss_data["cost"],
                "cost_inr": miss_data.get("cost_inr", miss_data["cost"] * 83.50),
                "provider": miss_data["provider"],
                "model": miss_data["final_model"]
            },
            "hit": {
                "cache_hit": hit_data["cache_hit"],
                "latency_ms": hit_data["latency_ms"],
                "cost_usd": hit_data["cost"],
                "cost_inr": hit_data.get("cost_inr", 0.0),
                "provider": hit_data["provider"],
                "model": hit_data["final_model"],
                "avoided_provider_calls": 1,
                "saved_usd": miss_data["cost"],
                "saved_inr": miss_data.get("cost_inr", miss_data["cost"] * 83.50),
                "latency_reduction_pct": round(((miss_data["latency_ms"] - hit_data["latency_ms"]) / miss_data["latency_ms"]) * 100, 2)
            }
        }
        print(f"Cache Miss: Latency = {miss_data['latency_ms']}ms | Cost = ${miss_data['cost']:.6f}")
        print(f"Cache Hit:  Latency = {hit_data['latency_ms']}ms | Cost = ${hit_data['cost']:.6f} | Reduction = {results['cache_benchmark']['hit']['latency_reduction_pct']}%")

        # ---------------------------------------------------------------------
        # PART 4: Baseline vs OptiRoute Cost Savings Across Workload
        # ---------------------------------------------------------------------
        print("\n--- CALCULATING COST SAVINGS ACROSS WORKLOAD ---")
        # Reference baseline: Flagship model (OpenAI GPT-4o @ $0.005/1k input, $0.015/1k output -> avg $0.010/1k tokens)
        FLAGSHIP_AVG_PER_TOKEN = 0.010 / 1000.0

        total_tokens_evaluated = sum(r.get("total_tokens", 100) for r in demo_results)
        optiroute_actual_cost = sum(r.get("cost", 0.0) for r in demo_results)
        baseline_cost = total_tokens_evaluated * FLAGSHIP_AVG_PER_TOKEN
        amount_saved = baseline_cost - optiroute_actual_cost
        savings_pct = ((baseline_cost - optiroute_actual_cost) / baseline_cost) * 100.0

        results["workload_savings"] = {
            "evaluated_requests": len(demo_results),
            "total_tokens_evaluated": total_tokens_evaluated,
            "baseline_model": "OpenAI GPT-4o Flagship ($10.00 / 1M tokens)",
            "baseline_cost_usd": round(baseline_cost, 6),
            "baseline_cost_inr": round(baseline_cost * 83.50, 4),
            "optiroute_cost_usd": round(optiroute_actual_cost, 6),
            "optiroute_cost_inr": round(optiroute_actual_cost * 83.50, 4),
            "amount_saved_usd": round(amount_saved, 6),
            "amount_saved_inr": round(amount_saved * 83.50, 4),
            "savings_percentage": round(savings_pct, 2)
        }
        print(f"Workload Baseline Cost: ${baseline_cost:.6f} (₹{baseline_cost*83.50:.4f})")
        print(f"OptiRoute Routed Cost:  ${optiroute_actual_cost:.6f} (₹{optiroute_actual_cost*83.50:.4f})")
        print(f"Amount Saved:           ${amount_saved:.6f} (₹{amount_saved*83.50:.4f}) -> {savings_pct:.2f}% Savings")

    # Output JSON to file for clean documentation inclusion
    with open("backend/tests/phase4_benchmark_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\nBenchmark results written to backend/tests/phase4_benchmark_results.json")

if __name__ == "__main__":
    asyncio.run(run_benchmarks())

