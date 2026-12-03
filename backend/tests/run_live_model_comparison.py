import asyncio
import os
import sys
import json
import time

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.providers.groq_provider import GroqProvider

async def test_live_groq_models():
    groq = GroqProvider()
    
    prompt = "Explain the difference between breadth-first search (BFS) and depth-first search (DFS) with time and space complexity in 3 concise bullet points."
    
    models = [
        {"key": "openai/gpt-oss-20b", "name": "Groq Fast OSS 20B", "tier": "SIMPLE", "input_rate": 0.0001, "output_rate": 0.0002},
        {"key": "qwen/qwen3.8-27b", "name": "Groq Qwen 27B", "tier": "MODERATE", "input_rate": 0.0002, "output_rate": 0.0005},
        {"key": "openai/gpt-oss-120b", "name": "Groq Flagship OSS 120B", "tier": "COMPLEX", "input_rate": 0.0005, "output_rate": 0.0015}
    ]

    results = []

    for m in models:
        print(f"Testing model: {m['name']} ({m['key']})...")
        t0 = time.time()
        res = await groq.generate_response(prompt=prompt, model_name=m["key"], max_tokens=300)
        dur = round((time.time() - t0) * 1000, 2)
        
        in_tok = res.get("input_tokens", 0)
        out_tok = res.get("output_tokens", 0)
        in_cost = (in_tok / 1000.0) * m["input_rate"]
        out_cost = (out_tok / 1000.0) * m["output_rate"]
        tot_cost = in_cost + out_cost
        
        entry = {
            "model_name": m["name"],
            "model_id": m["key"],
            "tier": m["tier"],
            "provider": "Groq Cloud LPU",
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "total_tokens": in_tok + out_tok,
            "input_cost_usd": round(in_cost, 6),
            "output_cost_usd": round(out_cost, 6),
            "total_cost_usd": round(tot_cost, 6),
            "total_cost_inr": round(tot_cost * 83.50, 4),
            "latency_ms": res.get("latency_ms", dur),
            "is_mock": res.get("is_mock", False),
            "response_preview": res.get("response_text", "")[:120].strip()
        }
        results.append(entry)
        print(f"  ✓ Tokens: in={in_tok}, out={out_tok} | Cost: ${tot_cost:.6f} (₹{tot_cost*83.50:.4f}) | Latency: {entry['latency_ms']}ms | Mock: {entry['is_mock']}")

    with open("backend/tests/phase4_live_model_comparison.json", "w") as f:
        json.dump(results, f, indent=2)

if __name__ == "__main__":
    asyncio.run(test_live_groq_models())

