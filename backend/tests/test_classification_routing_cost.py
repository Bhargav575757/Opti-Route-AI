from fastapi.testclient import TestClient
from sqlalchemy import func
from app.main import app
from app.core.database import SessionLocal
from app.models.request_log import RequestLog
from app.services.prompt_analyzer import prompt_analyzer_service
from app.ml.predict import predict_complexity
from app.services.llm_router import llm_router_service
from app.services.cost_tracker import cost_tracker_service

client = TestClient(app)


def test_simple_coding_and_basic_prompts_classified_simple():
    for prompt in [
        "Write a Python program to add two numbers.",
        "Print Hello World in Python.",
        "Write a Python function to check whether a number is even or odd.",
        "Explain what a Python variable is.",
    ]:
        nlp = prompt_analyzer_service.analyze(prompt)
        tier, conf = predict_complexity(prompt, nlp)
        assert tier == "SIMPLE", f"Expected SIMPLE for '{prompt}', got {tier} ({conf})"


def test_moderate_algorithmic_prompts_classified_moderate():
    for prompt in [
        "Write a Python program to find the second-largest element in an array without sorting.",
        "Implement binary search and explain its time complexity.",
        "Compare Logistic Regression and Random Forest with examples.",
    ]:
        nlp = prompt_analyzer_service.analyze(prompt)
        tier, conf = predict_complexity(prompt, nlp)
        assert tier == "MODERATE", f"Expected MODERATE for '{prompt}', got {tier} ({conf})"


def test_complex_architecture_prompts_classified_complex():
    for prompt in [
        "Design a scalable distributed microservices architecture with fault tolerance and load balancing.",
        "Build an enterprise RAG system with hybrid search, reranking, evaluation and hallucination reduction.",
        "Design an intelligent multi-provider LLM routing system with caching, fallback, cost optimization and quality evaluation.",
    ]:
        nlp = prompt_analyzer_service.analyze(prompt)
        tier, conf = predict_complexity(prompt, nlp)
        assert tier == "COMPLEX", f"Expected COMPLEX for '{prompt}', got {tier} ({conf})"


def test_simple_prefers_lightweight_and_complex_selects_capable():
    db = SessionLocal()
    simple_route = llm_router_service.route("SIMPLE", db=db)
    assert simple_route["selected_model"] != "nvidia/nemotron-3-ultra-550b-a55b:free"
    assert simple_route["capability_score"] <= 84.0

    complex_route = llm_router_service.route("COMPLEX", db=db)
    assert complex_route["capability_score"] >= 92.0


def test_cost_tracker_verified_free_missing_usage_and_unknown_pricing():
    # 1. Verified free model with real token usage -> $0.0000 verified_free
    free_res = cost_tracker_service.calculate_cost("liquid/lfm-3-1.7b:free", input_tokens=20, output_tokens=30)
    assert free_res["cost_usd"] == 0.0
    assert free_res["cost_status"] == "verified_free"

    # 2. Missing token usage -> usage_unavailable, NOT verified zero cost
    missing_usage = cost_tracker_service.calculate_cost("liquid/lfm-3-1.7b:free", input_tokens=0, output_tokens=0)
    assert missing_usage["cost_status"] == "usage_unavailable"
    assert missing_usage["cost_display"] == "Cost unavailable"

    # 3. Unknown pricing -> pricing_unavailable, NOT verified zero cost
    unknown_price = cost_tracker_service.calculate_cost("unknown/nonexistent-model", input_tokens=50, output_tokens=50)
    assert unknown_price["cost_status"] == "pricing_unavailable"
    assert unknown_price["cost_display"] == "Cost unavailable"


def test_analytics_cost_matches_sqlite_records():
    db = SessionLocal()
    db_cost = round(float(db.query(func.sum(RequestLog.cost)).scalar() or 0.0), 4)
    res = client.get("/api/v1/analytics/overview")
    assert res.status_code == 200
    assert res.json()["overview"]["total_cost"] == db_cost
