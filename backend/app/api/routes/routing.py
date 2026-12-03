import uuid
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.routing import RoutingTestRequest, RoutingTestResponse
from app.services.prompt_analyzer import prompt_analyzer_service
from app.services.complexity_classifier import complexity_classifier_service
from app.services.llm_router import llm_router_service, DEFAULT_MODEL_REGISTRY
from app.services.chat_service import chat_service
from app.models.user import User
from app.api.dependencies import get_optional_user

router = APIRouter()

@router.post("/routing/test", response_model=RoutingTestResponse)
async def test_routing(
    payload: RoutingTestRequest,
    db: Session = Depends(get_db),
    optional_user: Optional[User] = Depends(get_optional_user),
):
    nlp_feats = prompt_analyzer_service.analyze(payload.prompt)
    complexity, conf = complexity_classifier_service.classify(payload.prompt, nlp_feats)
    route_res = llm_router_service.route(
        complexity=complexity,
        preferred_model=payload.preferred_model,
        strategy=payload.strategy,
        nlp_features=nlp_feats,
        confidence=conf,
        db=db
    )

    source_label = chat_service.normalize_source(payload.source or "Model Evaluation")
    req_id = f"eval-{uuid.uuid4().hex[:10]}"
    saved_session_id = payload.session_id

    if optional_user is not None and payload.save_to_history:
        existing_assistant = chat_service.find_message_by_key(
            db,
            client_request_key=payload.client_request_key,
            role="assistant",
            user_id=optional_user.id,
        )
        if existing_assistant:
            saved_session_id = existing_assistant.session_id
            req_id = existing_assistant.request_id or req_id
        else:
            if not saved_session_id:
                prompt_clean = payload.prompt.strip()
                title_snippet = prompt_clean[:35] + ("..." if len(prompt_clean) > 35 else "")
                sess = chat_service.create_session(
                    db,
                    user_id=optional_user.id,
                    title=title_snippet,
                    source=source_label,
                    test_status="EVALUATED",
                )
                saved_session_id = sess.session_id

            chat_service.add_message(
                db,
                session_id=saved_session_id,
                role="user",
                content=payload.prompt.strip(),
                source=source_label,
                test_status="EVALUATED",
                client_request_key=payload.client_request_key,
                user_id=optional_user.id,
            )

            eval_summary = (
                f"Routing Evaluation Summary\n\n"
                f"Selected Model: {route_res['selected_model']} ({route_res.get('provider', 'mock')})\n"
                f"Detected Complexity: {complexity} ({round(conf * 100)}% confidence)\n"
                f"Strategy: {route_res.get('routing_strategy', 'cost_optimized')}\n"
                f"Estimated Cost: ₹{float(route_res.get('estimated_cost_inr', 0.0)):.4f} / 1k tokens\n"
                f"Expected Latency: {route_res['expected_latency_ms']} ms\n"
                f"Capability Match: {route_res['capability_score']}%\n\n"
                f"Reasoning: {route_res['routing_reason']}"
            )

            chat_service.add_message(
                db,
                session_id=saved_session_id,
                role="assistant",
                content=eval_summary,
                model=route_res["selected_model"],
                provider=route_res.get("provider", "mock"),
                complexity=complexity,
                complexity_confidence=conf,
                routing_reason=route_res["routing_reason"],
                input_tokens=None,
                output_tokens=None,
                total_tokens=None,
                cost_usd=0.0,
                cost_inr=0.0,
                cost_status="evaluation_only",
                cost_display="N/A (Routing Evaluation)",
                request_id=req_id,
                source=source_label,
                test_status="EVALUATED",
                client_request_key=payload.client_request_key,
                latency_ms=float(route_res["expected_latency_ms"]),
                user_id=optional_user.id,
            )

    return RoutingTestResponse(
        prompt=payload.prompt,
        complexity=complexity,
        confidence=conf,
        selected_model=route_res["selected_model"],
        provider=route_res.get("provider", "mock"),
        strategy=route_res.get("routing_strategy", "cost_optimized"),
        reasoning=route_res["routing_reason"],
        estimated_cost=route_res["estimated_cost"],
        estimated_cost_inr=route_res.get("estimated_cost_inr", 0.0),
        expected_latency_ms=route_res["expected_latency_ms"],
        capability_match=route_res["capability_score"],
        session_id=saved_session_id,
        request_id=req_id,
        source=source_label,
        test_status="EVALUATED",
    )

@router.get("/routing/rules")
async def get_routing_rules():
    return {
        "supported_strategies": ["cost_optimized", "balanced", "performance_first"],
        "default_models": DEFAULT_MODEL_REGISTRY
    }
