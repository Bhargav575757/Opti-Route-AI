import pytest
from app.services.llm_router import llm_router_service
from app.services.escalation_service import escalation_service
from app.core.database import SessionLocal
from app.models.llm_model import LLMModel

def test_three_functional_routing_strategies():
    # Strategy 1: Cost Optimized
    cost_opt = llm_router_service.route(
        complexity="SIMPLE",
        strategy="cost_optimized"
    )
    assert cost_opt["routing_strategy"] == "cost_optimized"
    assert "selected_model" in cost_opt
    assert "provider" in cost_opt
    assert "routing_reason" in cost_opt
    assert cost_opt["estimated_cost"] <= 0.002

    # Strategy 2: Performance First
    perf_first = llm_router_service.route(
        complexity="COMPLEX",
        strategy="performance_first"
    )
    assert perf_first["routing_strategy"] == "performance_first"
    assert perf_first["capability_score"] >= 90.0

    # Strategy 3: Balanced
    balanced = llm_router_service.route(
        complexity="MODERATE",
        strategy="balanced"
    )
    assert balanced["routing_strategy"] == "balanced"
    assert "optimal equilibrium" in balanced["routing_reason"].lower() or "balanced" in balanced["routing_reason"].lower()

def test_disabled_model_filtering():
    db = SessionLocal()
    # Find or seed a mock model and deactivate it
    model = db.query(LLMModel).filter(LLMModel.name == "mock-fast").first()
    if not model:
        model = LLMModel(
            name="mock-fast", display_name="Mock Fast", provider="mock", tier="SIMPLE",
            cost_per_1k_input=0.0001, cost_per_1k_output=0.0002, avg_latency_ms=100.0,
            capability_score=70.0, is_active=True
        )
        db.add(model)
        db.commit()

    # Deactivate mock-fast
    model.is_active = False
    db.commit()

    # Route with DB session passed
    route_res = llm_router_service.route(
        complexity="SIMPLE",
        strategy="cost_optimized",
        db=db
    )
    # mock-fast must NOT be selected because it is inactive
    assert route_res["selected_model"] != "mock-fast"

    # Restore active state
    model.is_active = True
    db.commit()
    db.close()

def test_escalation_loop_prevention():
    # Escalation from lowest tier
    should_esc, next_model, reason = escalation_service.determine_escalation(
        current_model="mock-fast",
        current_escalation_count=0,
        max_escalations=2
    )
    assert should_esc is True
    assert next_model != "mock-fast"

    # Escalating when already at top tier model (e.g., mock-advanced or gpt-4o)
    should_esc_top, final_model, top_reason = escalation_service.determine_escalation(
        current_model="mock-advanced",
        current_escalation_count=0,
        max_escalations=2,
        visited_models=["mock-fast", "mock-balanced", "mock-advanced"]
    )
    # MUST prevent loop
    assert should_esc_top is False
    assert final_model == "mock-advanced"
    assert "no higher tier" in top_reason.lower() or "limit" in top_reason.lower() or "preserving" in top_reason.lower()

    # Exceeding max escalations
    should_esc_max, _, max_reason = escalation_service.determine_escalation(
        current_model="mock-balanced",
        current_escalation_count=2,
        max_escalations=2
    )
    assert should_esc_max is False
    assert "limit" in max_reason.lower() or "maximum" in max_reason.lower()

