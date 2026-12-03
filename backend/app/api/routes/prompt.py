import time
import uuid
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from app.core.database import get_db
from app.schemas.prompt import PromptProcessRequest, PromptProcessResponse, ProcessStepDetail
from app.services.prompt_analyzer import prompt_analyzer_service
from app.services.complexity_classifier import complexity_classifier_service
from app.services.llm_router import llm_router_service
from app.services.llm_service import llm_execution_service
from app.services.quality_verifier import quality_verifier_service
from app.services.escalation_service import escalation_service
from app.services.cache_service import cache_service
from app.services.cost_tracker import cost_tracker_service
from app.services.chat_service import chat_service
from app.services.usage_service import usage_service
from app.models.request_log import RequestLog
from app.models.user import User
from app.api.dependencies import get_optional_user
from app.core.config import settings
from app.core.circuit_breaker import circuit_breaker

logger = logging.getLogger("optiroute.prompt")

router = APIRouter()

@router.post("/prompt/process", response_model=PromptProcessResponse)
async def process_prompt(
    payload: PromptProcessRequest, 
    db: Session = Depends(get_db),
    optional_user: Optional[User] = Depends(get_optional_user)
):
    start_total_time = time.time()
    req_id = f"req-{uuid.uuid4().hex[:10]}"
    pipeline_steps = []
    user_id = optional_user.id if optional_user else None

    # Step 1: Input Validation
    step_start = time.time()
    prompt_text = payload.prompt.strip()
    if not prompt_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Prompt text cannot be empty or solely whitespace."
        )
    
    pipeline_steps.append(ProcessStepDetail(
        step="1. INPUT VALIDATION",
        status="SUCCESS",
        latency_ms=round((time.time() - step_start) * 1000, 2),
        detail={"prompt_length": len(prompt_text), "user_authenticated": bool(optional_user)}
    ))

    # Budget / Usage Limit Check (only blocks if user explicitly configured 'block')
    if user_id is not None:
        budget_allowed, budget_msg = usage_service.check_budget_before_request(db, user_id)
        if not budget_allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=budget_msg,
            )
        if budget_msg:
            pipeline_steps.append(ProcessStepDetail(
                step="1b. BUDGET WARNING",
                status="WARNING",
                latency_ms=0.0,
                detail={"message": budget_msg}
            ))

    # Session Management: attach user_id when available
    source_label = chat_service.normalize_source(payload.source)
    current_session_id = payload.session_id
    if not current_session_id:
        title_snippet = prompt_text[:35] + ("..." if len(prompt_text) > 35 else "")
        new_sess = chat_service.create_session(
            db, 
            user_id=user_id, 
            title=title_snippet,
            source=source_label,
        )
        current_session_id = new_sess.session_id

    # Record User Message in Chat History (deduplicated via client_request_key)
    chat_service.add_message(
        db,
        session_id=current_session_id,
        role="user",
        content=prompt_text,
        source=source_label,
        client_request_key=payload.client_request_key,
        user_id=user_id
    )

    # Step 2: Cache Check
    step_start = time.time()
    cached_payload = None
    if settings.CACHE_ENABLED and not payload.force_no_cache:
        cached_payload = await cache_service.get_cached_response(prompt_text, db=db)

    if cached_payload:
        pipeline_steps.append(ProcessStepDetail(
            step="2. CACHE CHECK",
            status="CACHE HIT",
            latency_ms=round((time.time() - step_start) * 1000, 2),
            detail={"cache_status": "HIT", "saved_cost": cached_payload.get("cost_saved", 0.005)}
        ))
        
        cached_bench = {
            **(cached_payload.get("benchmark_comparison") or {}),
            "is_cached_comparison": True,
            "actual_cost_inr": 0.0,
            "actual_cost_status": "verified_free",
        } if cached_payload.get("benchmark_comparison") else None

        # Save Assistant Response in Chat History
        chat_service.add_message(
            db,
            session_id=current_session_id,
            role="assistant",
            content=cached_payload.get("response", ""),
            model=cached_payload.get("selected_model", "cache"),
            provider="cache",
            complexity=cached_payload.get("complexity", "SIMPLE"),
            complexity_confidence=cached_payload.get("complexity_confidence", 0.95),
            routing_reason="Cached response served directly from persistent cache.",
            input_tokens=0,
            output_tokens=0,
            total_tokens=0,
            cost_usd=0.0,
            cost_inr=0.0,
            cost_status="verified_free",
            cost_display="₹0.00 (Cached)",
            benchmark_comparison=cached_bench,
            request_id=req_id,
            source=source_label,
            test_status="CACHED",
            client_request_key=payload.client_request_key,
            quality_score=cached_payload.get("quality_score", 90.0),
            cache_hit=True,
            latency_ms=round((time.time() - start_total_time) * 1000, 2),
            user_id=user_id
        )

        # Persist cache-hit RequestLog (counts as a request with 0 new inference tokens)
        try:
            cached_log = RequestLog(
                request_id=req_id,
                user_id=user_id,
                prompt=prompt_text,
                response=cached_payload.get("response", ""),
                prompt_length=len(prompt_text),
                word_count=len(prompt_text.split()),
                estimated_tokens=max(1, int(len(prompt_text) / 4)),
                complexity=cached_payload.get("complexity", "SIMPLE"),
                complexity_confidence=cached_payload.get("complexity_confidence", 0.95),
                nlp_features=cached_payload.get("nlp_features"),
                initial_model=cached_payload.get("selected_model", "cache"),
                selected_model=cached_payload.get("final_model", cached_payload.get("selected_model", "cache")),
                actual_provider="cache",
                routing_reason="Cached response served directly from persistent cache.",
                cache_hit=True,
                input_tokens=0,
                output_tokens=0,
                total_tokens=0,
                cost=0.0,
                cost_usd=0.0,
                cost_inr=0.0,
                actual_cost_status="verified_free",
                cost_saved=cached_payload.get("cost_saved", 0.005),
                cost_saved_usd=cached_payload.get("cost_saved", 0.005),
                cost_saved_inr=round(cached_payload.get("cost_saved", 0.005) * settings.USD_TO_INR_RATE, 4),
                currency_code="INR",
                latency_ms=round((time.time() - start_total_time) * 1000, 2),
                quality_score=cached_payload.get("quality_score", 90.0),
                quality_status="PASS",
                quality_reason="Served from verified high-quality cache.",
            )
            db.add(cached_log)
            db.commit()
        except Exception as e:
            logger.error(f"Failed to commit cached request log: {e}")
            db.rollback()

        return PromptProcessResponse(
            request_id=req_id,
            session_id=current_session_id,
            prompt=prompt_text,
            response=cached_payload.get("response", ""),
            cache_hit=True,
            complexity=cached_payload.get("complexity", "SIMPLE"),
            complexity_confidence=cached_payload.get("complexity_confidence", 0.95),
            nlp_features=cached_payload.get("nlp_features", {
                "length": len(prompt_text), 
                "word_count": len(prompt_text.split()),
                "estimated_tokens": max(1, int(len(prompt_text) / 4)), 
                "has_question": True,
                "has_code_request": False, 
                "requires_reasoning": False, 
                "has_constraints": False,
                "sentence_count": 1, 
                "keywords": []
            }),
            initial_model=cached_payload.get("selected_model", "cache"),
            selected_model=cached_payload.get("selected_model", "cache"),
            final_model=cached_payload.get("final_model", "cache"),
            provider="cache",
            routing_strategy=cached_payload.get("routing_strategy", "cached"),
            is_mock=False,
            routing_reason="Cached response served directly from persistent cache.",
            quality_score=cached_payload.get("quality_score", 90.0),
            quality_status="PASS",
            quality_reason="Served from verified high-quality cache.",
            is_escalated=False,
            escalation_count=0,
            input_tokens=0,
            output_tokens=0,
            total_tokens=0,
            cost=0.0,
            cost_usd=0.0,
            cost_inr=0.0,
            cost_saved=cached_payload.get("cost_saved", 0.005),
            cost_saved_usd=cached_payload.get("cost_saved", 0.005),
            cost_saved_inr=round(cached_payload.get("cost_saved", 0.005) * settings.USD_TO_INR_RATE, 4),
            cost_status="verified_free",
            cost_display="₹0.00 (Cached)",
            currency_code="INR",
            benchmark_comparison={
                **(cached_payload.get("benchmark_comparison") or {}),
                "is_cached_comparison": True,
                "actual_cost_inr": 0.0,
                "actual_cost_status": "verified_free",
            } if cached_payload.get("benchmark_comparison") else None,
            source=source_label,
            test_status="CACHED",
            latency_ms=round((time.time() - start_total_time) * 1000, 2),
            pipeline_steps=pipeline_steps
        )

    pipeline_steps.append(ProcessStepDetail(
        step="2. CACHE CHECK",
        status="CACHE MISS",
        latency_ms=round((time.time() - step_start) * 1000, 2),
        detail={"cache_status": "MISS"}
    ))

    # Step 3: NLP Prompt Feature Analysis
    step_start = time.time()
    nlp_features = prompt_analyzer_service.analyze(prompt_text)
    pipeline_steps.append(ProcessStepDetail(
        step="3. NLP ANALYSIS",
        status="SUCCESS",
        latency_ms=round((time.time() - step_start) * 1000, 2),
        detail=nlp_features
    ))

    # Step 4: Complexity Classification
    step_start = time.time()
    complexity_tier, confidence = complexity_classifier_service.classify(prompt_text, nlp_features)
    pipeline_steps.append(ProcessStepDetail(
        step="4. COMPLEXITY CLASSIFICATION",
        status="SUCCESS",
        latency_ms=round((time.time() - step_start) * 1000, 2),
        detail={"tier": complexity_tier, "confidence": confidence}
    ))

    # Step 5: Intelligent LLM Routing
    step_start = time.time()
    routing_strategy = payload.routing_strategy or settings.ROUTING_STRATEGY or "cost_optimized"
    routing_result = llm_router_service.route(
        complexity=complexity_tier, 
        preferred_model=payload.preferred_model,
        strategy=routing_strategy,
        nlp_features=nlp_features,
        confidence=confidence,
        db=db,
        free_only=payload.free_only
    )
    initial_model = routing_result["selected_model"]
    selected_provider = routing_result.get("provider", "groq")
    
    pipeline_steps.append(ProcessStepDetail(
        step="5. LLM ROUTING",
        status="SUCCESS",
        latency_ms=round((time.time() - step_start) * 1000, 2),
        detail=routing_result
    ))

    # Step 6: Response Generation (with Circuit Breaker, Tiered Timeouts/Deadlines, & Multi-Provider Fallback)
    step_start = time.time()
    tier_provider_timeout = settings.get_provider_timeout(complexity_tier)
    tier_request_deadline = settings.get_request_deadline(complexity_tier)
    request_deadline = time.monotonic() + tier_request_deadline
    candidates_to_try = [{"model": initial_model, "provider": selected_provider}] + routing_result.get("fallback_candidates", [])
    gen_result = None
    fallback_errors = []
    tried_pairs = set()
    failed_providers = set()
    attempt_num = 0
    last_cb_state = "CLOSED"

    for cand in candidates_to_try:
        cand_prov = (cand.get("provider") or "").lower()
        cand_model = cand.get("model") or ""
        pair = (cand_prov, cand_model)
        if pair in tried_pairs or cand_prov in failed_providers:
            continue
        tried_pairs.add(pair)

        cb_state = await circuit_breaker.get_state(cand_prov)
        if cb_state == "OPEN":
            fallback_errors.append({
                "model": cand_model,
                "provider": cand_prov,
                "error": "Skipped: circuit breaker OPEN",
                "circuit_state": "OPEN",
            })
            logger.info(
                f"[PROVIDER SKIP] provider={cand_prov} model={cand_model} circuit_state=OPEN reason=cooldown_active"
            )
            continue

        remaining_sec = request_deadline - time.monotonic()
        if remaining_sec <= 0.5:
            fallback_errors.append({
                "model": cand_model,
                "provider": cand_prov,
                "error": "Overall request deadline exceeded",
                "circuit_state": cb_state,
            })
            logger.warning(
                f"[REQUEST DEADLINE] tier={complexity_tier} deadline={tier_request_deadline}s exceeded before provider={cand_prov} model={cand_model}"
            )
            break

        attempt_num += 1
        attempt_timeout = min(tier_provider_timeout, max(1.0, remaining_sec))
        attempt_t0 = time.monotonic()
        try:
            gen_result = await llm_execution_service.generate(
                prompt_text, cand_model, provider=cand_prov, timeout=attempt_timeout
            )
            attempt_ms = round((time.monotonic() - attempt_t0) * 1000, 2)
            last_cb_state = await circuit_breaker.record_success(cand_prov)
            logger.info(
                f"[PROVIDER ATTEMPT] attempt={attempt_num} provider={cand_prov} model={cand_model} "
                f"status=SUCCESS duration_ms={attempt_ms} circuit_state={last_cb_state}"
            )
            if attempt_num > 1 or fallback_errors:
                pipeline_steps.append(ProcessStepDetail(
                    step="6b. PROVIDER FALLBACK",
                    status="FALLBACK",
                    latency_ms=gen_result["latency_ms"],
                    detail={
                        "failed_attempts": fallback_errors,
                        "fallback_model": gen_result["model"],
                        "fallback_provider": gen_result["provider"],
                        "fallback_reason": fallback_errors[-1]["error"] if fallback_errors else "Primary failed",
                        "circuit_state": last_cb_state,
                    }
                ))
            break
        except Exception as prov_err:
            attempt_ms = round((time.monotonic() - attempt_t0) * 1000, 2)
            err_str = str(prov_err)[:150]
            failed_providers.add(cand_prov)
            new_cb_state = await circuit_breaker.record_failure(cand_prov, err_str)
            last_cb_state = new_cb_state
            fallback_errors.append({
                "model": cand_model,
                "provider": cand_prov,
                "error": err_str,
                "attempt": attempt_num,
                "attempt_duration_ms": attempt_ms,
                "circuit_state": new_cb_state,
            })
            logger.warning(
                f"[PROVIDER ATTEMPT] attempt={attempt_num} provider={cand_prov} model={cand_model} "
                f"status=FAILED duration_ms={attempt_ms} circuit_state={new_cb_state} error={err_str}"
            )

    if gen_result is None:
        total_ms = round((time.time() - start_total_time) * 1000, 2)
        try:
            sess = chat_service.get_session(db, current_session_id, user_id=user_id)
            if sess:
                sess.test_status = "FAILED"
                db.commit()
            failed_log = RequestLog(
                request_id=req_id,
                user_id=user_id,
                prompt=prompt_text,
                response="",
                prompt_length=nlp_features["length"],
                word_count=nlp_features["word_count"],
                estimated_tokens=nlp_features["estimated_tokens"],
                complexity=complexity_tier,
                complexity_confidence=confidence,
                nlp_features=nlp_features,
                initial_model=initial_model,
                selected_model=initial_model,
                actual_provider=selected_provider,
                routing_reason=routing_result.get("routing_reason"),
                cache_hit=False,
                input_tokens=0,
                output_tokens=0,
                total_tokens=0,
                cost=0.0,
                cost_usd=0.0,
                cost_inr=0.0,
                actual_cost_status="failed",
                currency_code="INR",
                latency_ms=total_ms,
                quality_score=0.0,
                quality_status="FAIL",
                quality_reason="All available LLM providers failed.",
            )
            db.add(failed_log)
            db.commit()
        except Exception:
            db.rollback()
        logger.error(
            f"[REQUEST FAILED] total_duration_ms={total_ms} attempts={attempt_num} errors={fallback_errors}"
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"All available LLM providers failed: {fallback_errors}"
        )
    current_response_text = gen_result["response_text"]
    current_model = gen_result["model"]
    input_tokens = gen_result["input_tokens"]
    output_tokens = gen_result["output_tokens"]
    is_mock = gen_result.get("is_mock", False)
    actual_provider = gen_result.get("provider", selected_provider)
    gen_latency = gen_result["latency_ms"]

    pipeline_steps.append(ProcessStepDetail(
        step="6. RESPONSE GENERATION",
        status="SUCCESS",
        latency_ms=gen_latency,
        detail={
            "model": current_model, 
            "provider": actual_provider,
            "is_mock": is_mock,
            "input_tokens": input_tokens, 
            "output_tokens": output_tokens
        }
    ))

    # Step 7: Quality Verification
    step_start = time.time()
    q_thresh = payload.override_quality_threshold or settings.QUALITY_THRESHOLD
    quality_res = quality_verifier_service.verify(
        prompt_text, 
        current_response_text, 
        nlp_features, 
        quality_threshold=q_thresh
    )
    
    pipeline_steps.append(ProcessStepDetail(
        step="7. QUALITY VERIFICATION",
        status="PASS" if quality_res["passed"] else "FAIL",
        latency_ms=round((time.time() - step_start) * 1000, 2),
        detail=quality_res
    ))

    # Step 8: Auto-Escalation (Preventing selection loops)
    is_escalated = False
    escalation_count = 0
    escalated_from = None
    visited_models = [current_model]

    if not quality_res["passed"]:
        should_escalate, next_model, esc_reason = escalation_service.determine_escalation(
            current_model=current_model, 
            current_escalation_count=escalation_count,
            visited_models=visited_models
        )

        if should_escalate and next_model != current_model:
            step_start = time.time()
            try:
                sec_gen_result = await llm_execution_service.generate(prompt_text, next_model)
                escalation_count += 1
                is_escalated = True
                escalated_from = current_model
                visited_models.append(next_model)
                current_response_text = sec_gen_result["response_text"]
                current_model = sec_gen_result["model"]
                actual_provider = sec_gen_result.get("provider", actual_provider)
                is_mock = sec_gen_result.get("is_mock", False)
                input_tokens += sec_gen_result["input_tokens"]
                output_tokens += sec_gen_result["output_tokens"]

                quality_res = quality_verifier_service.verify(
                    prompt_text,
                    current_response_text,
                    nlp_features,
                    quality_threshold=q_thresh
                )

                pipeline_steps.append(ProcessStepDetail(
                    step="8. AUTO-ESCALATION",
                    status="ESCALATED",
                    latency_ms=round((time.time() - step_start) * 1000, 2),
                    detail={
                        "from_model": escalated_from,
                        "to_model": current_model,
                        "escalation_reason": esc_reason,
                        "new_quality_score": quality_res["quality_score"]
                    }
                ))
            except Exception as esc_err:
                logger.warning(f"Auto-escalation to '{next_model}' failed: {esc_err}. Preserving initial response.")

    # Step 9: Cost Calculation & Complexity-Based Paid Benchmark Comparison (INR)
    cost_data = cost_tracker_service.calculate_cost(current_model, input_tokens, output_tokens)
    benchmark_data = cost_tracker_service.calculate_benchmarks(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        actual_cost_inr=cost_data["cost_inr"],
        actual_cost_status=cost_data["cost_status"],
        complexity=complexity_tier,
        exchange_rate=cost_data.get("exchange_rate_used"),
        is_cached=False,
    )
    total_latency = round((time.time() - start_total_time) * 1000, 2)

    routing_debug = {
        "prompt_preview": prompt_text[:120],
        "detected_complexity": complexity_tier,
        "confidence": confidence,
        "coding_detected": bool(nlp_features.get("has_code_request", False)),
        "routing_strategy": routing_strategy,
        "candidate_models": routing_result.get("candidate_models", []),
        "routing_reason": routing_result.get("routing_reason"),
        "selected_model": current_model,
        "provider": actual_provider,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "model_pricing": cost_data.get("model_pricing"),
        "cost_status": cost_data.get("cost_status"),
        "cost_display": cost_data.get("cost_display"),
        "final_cost_usd": cost_data.get("cost_usd"),
        "circuit_breaker_state": last_cb_state,
        "attempts": attempt_num,
        "total_duration_ms": total_latency,
    }
    logger.info(
        f"[ROUTING DEBUG] complexity={complexity_tier} ({confidence}) coding={routing_debug['coding_detected']} "
        f"strategy={routing_strategy} selected={current_model} ({actual_provider}) "
        f"attempts={attempt_num} cb_state={last_cb_state} total_ms={total_latency} "
        f"tokens=({input_tokens},{output_tokens}) cost={cost_data.get('cost_display')}"
    )

    # Save Assistant Response in Chat History
    final_test_status = payload.test_status or "SUCCESS"
    chat_service.add_message(
        db,
        session_id=current_session_id,
        role="assistant",
        content=current_response_text,
        model=current_model,
        provider=actual_provider,
        complexity=complexity_tier,
        complexity_confidence=confidence,
        routing_reason=routing_result.get("routing_reason"),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=input_tokens + output_tokens,
        cost_usd=cost_data["cost_usd"],
        cost_inr=cost_data["cost_inr"],
        cost_status=cost_data.get("cost_status"),
        cost_display=cost_data.get("cost_display"),
        benchmark_comparison=benchmark_data,
        request_id=req_id,
        source=source_label,
        test_status=final_test_status,
        client_request_key=payload.client_request_key,
        quality_score=quality_res["quality_score"],
        cache_hit=False,
        latency_ms=total_latency,
        user_id=user_id
    )

    response_payload = {
        "response": current_response_text,
        "complexity": complexity_tier,
        "complexity_confidence": confidence,
        "selected_model": initial_model,
        "final_model": current_model,
        "provider": actual_provider,
        "routing_strategy": routing_strategy,
        "is_mock": is_mock,
        "nlp_features": nlp_features,
        "quality_score": quality_res["quality_score"],
        "cost_saved": cost_data["cost_saved"],
        "benchmark_comparison": benchmark_data,
    }

    # Step 10: Store in Persistent Cache (Redis + DB CacheEntry)
    if settings.CACHE_ENABLED and quality_res["passed"]:
        await cache_service.cache_response(
            prompt_text, 
            response_payload, 
            ttl=settings.DEFAULT_CACHE_TTL,
            db=db
        )

    # Step 11: Store Request Log
    try:
        log_record = RequestLog(
            request_id=req_id,
            user_id=user_id,
            prompt=prompt_text,
            response=current_response_text,
            prompt_length=nlp_features["length"],
            word_count=nlp_features["word_count"],
            estimated_tokens=nlp_features["estimated_tokens"],
            complexity=complexity_tier,
            complexity_confidence=confidence,
            nlp_features=nlp_features,
            initial_model=initial_model,
            selected_model=current_model,
            actual_provider=actual_provider,
            routing_reason=routing_result["routing_reason"],
            cache_hit=False,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cost=cost_data["cost"],
            cost_usd=cost_data["cost_usd"],
            cost_inr=cost_data["cost_inr"],
            actual_cost_status=cost_data["cost_status"],
            cost_saved=cost_data["cost_saved"],
            cost_saved_usd=cost_data["cost_saved_usd"],
            cost_saved_inr=cost_data["cost_saved_inr"],
            gpt4o_equivalent_inr=benchmark_data.get("gpt4o_equivalent_inr"),
            claude_sonnet_equivalent_inr=benchmark_data.get("claude_sonnet_equivalent_inr"),
            claude_haiku_equivalent_inr=benchmark_data.get("claude_haiku_equivalent_inr"),
            benchmark_pricing_version=benchmark_data.get("pricing_version"),
            exchange_rate_used=benchmark_data.get("exchange_rate_used"),
            currency_code="INR",
            benchmark_details=benchmark_data,
            latency_ms=total_latency,
            quality_score=quality_res["quality_score"],
            quality_status=quality_res["quality_status"],
            quality_reason=quality_res["quality_reason"],
            is_escalated=is_escalated,
            escalation_count=escalation_count,
            escalated_from_model=escalated_from
        )
        db.add(log_record)
        db.commit()
    except Exception as e:
        logger.error(f"Failed to commit request log: {e}")
        db.rollback()

    return PromptProcessResponse(
        request_id=req_id,
        session_id=current_session_id,
        prompt=prompt_text,
        response=current_response_text,
        cache_hit=False,
        complexity=complexity_tier,
        complexity_confidence=confidence,
        nlp_features=nlp_features,
        initial_model=initial_model,
        selected_model=initial_model,
        final_model=current_model,
        provider=actual_provider,
        routing_strategy=routing_strategy,
        is_mock=is_mock,
        routing_reason=routing_result["routing_reason"],
        quality_score=quality_res["quality_score"],
        quality_status=quality_res["quality_status"],
        quality_reason=quality_res["quality_reason"],
        is_escalated=is_escalated,
        escalation_count=escalation_count,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=input_tokens + output_tokens,
        cost=cost_data["cost_usd"],
        cost_usd=cost_data["cost_usd"],
        cost_inr=cost_data["cost_inr"],
        cost_saved=cost_data["cost_saved_usd"],
        cost_saved_usd=cost_data["cost_saved_usd"],
        cost_saved_inr=cost_data["cost_saved_inr"],
        cost_status=cost_data.get("cost_status", "verified_free"),
        cost_display=cost_data.get("cost_display", "₹0.00"),
        currency_code="INR",
        benchmark_comparison=benchmark_data,
        routing_debug=routing_debug,
        source=source_label,
        test_status=final_test_status,
        latency_ms=total_latency,
        pipeline_steps=pipeline_steps
    )
