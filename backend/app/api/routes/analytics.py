from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from app.core.database import get_db
from app.core.config import settings
from app.models.request_log import RequestLog
from app.schemas.analytics import OverviewStats, AnalyticsOverviewResponse, CostChartPoint, UsageDistribution
from app.services.cache_service import cache_service
from app.services.cost_tracker import cost_tracker_service

router = APIRouter()


@router.get("/analytics/overview", response_model=AnalyticsOverviewResponse)
async def get_analytics_overview(
    start_date: Optional[str] = Query(None, description="Filter start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Filter end date (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    base_q = db.query(RequestLog)
    date_col = func.date(RequestLog.created_at)
    if start_date:
        base_q = base_q.filter(date_col >= start_date)
    if end_date:
        base_q = base_q.filter(date_col <= end_date)

    total_requests = base_q.with_entities(func.count(RequestLog.id)).scalar() or 0
    total_cost = base_q.with_entities(func.sum(RequestLog.cost)).scalar() or 0.0
    total_cost_inr_sum = base_q.with_entities(func.sum(RequestLog.cost_inr)).scalar() or 0.0
    cost_saved = base_q.with_entities(func.sum(RequestLog.cost_saved)).scalar() or 0.0
    cost_saved_inr_sum = base_q.with_entities(func.sum(RequestLog.cost_saved_inr)).scalar() or 0.0

    cache_hits = base_q.filter(RequestLog.cache_hit == True).with_entities(func.count(RequestLog.id)).scalar() or 0
    cache_hit_rate = round((cache_hits / total_requests * 100), 2) if total_requests > 0 else 0.0

    avg_latency = base_q.with_entities(func.avg(RequestLog.latency_ms)).scalar() or 0.0
    avg_quality = base_q.with_entities(func.avg(RequestLog.quality_score)).scalar() or 0.0

    overview = OverviewStats(
        total_requests=total_requests,
        total_cost=round(float(total_cost), 4),
        total_cost_inr=round(float(total_cost_inr_sum or (total_cost * settings.USD_TO_INR_RATE)), 4),
        cost_saved=round(float(cost_saved), 4),
        cost_saved_inr=round(float(cost_saved_inr_sum or (cost_saved * settings.USD_TO_INR_RATE)), 4),
        cache_hit_rate=cache_hit_rate,
        avg_latency_ms=round(float(avg_latency), 1),
        avg_quality_score=round(float(avg_quality), 1),
    )

    timeline_query = (
        base_q.with_entities(
            date_col.label("day"),
            func.sum(RequestLog.cost).label("actual_cost"),
            func.sum(RequestLog.cost_inr).label("actual_cost_inr"),
            func.sum(RequestLog.cost_saved).label("saved_cost"),
            func.sum(RequestLog.cost_saved_inr).label("saved_cost_inr"),
        )
        .group_by(date_col)
        .order_by(date_col.asc())
        .limit(30)
        .all()
    )

    cost_timeline = []
    for day_str, act_cost, act_inr, sav_cost, sav_inr in timeline_query:
        c_usd = float(act_cost or 0.0)
        s_usd = float(sav_cost or 0.0)
        cost_timeline.append(
            CostChartPoint(
                date=str(day_str),
                actual_cost=round(c_usd, 4),
                actual_cost_inr=round(float(act_inr or (c_usd * settings.USD_TO_INR_RATE)), 4),
                saved_cost=round(s_usd, 4),
                saved_cost_inr=round(float(sav_inr or (s_usd * settings.USD_TO_INR_RATE)), 4),
            )
        )

    models_query = (
        base_q.with_entities(RequestLog.selected_model, func.count(RequestLog.id))
        .group_by(RequestLog.selected_model)
        .all()
    )
    model_usage = [
        UsageDistribution(
            name=model_name,
            value=count,
            percentage=round((count / total_requests * 100), 1) if total_requests > 0 else 0.0,
        )
        for model_name, count in models_query
    ]

    complexity_query = (
        base_q.with_entities(RequestLog.complexity, func.count(RequestLog.id))
        .group_by(RequestLog.complexity)
        .all()
    )
    complexity_breakdown = [
        UsageDistribution(
            name=comp,
            value=count,
            percentage=round((count / total_requests * 100), 1) if total_requests > 0 else 0.0,
        )
        for comp, count in complexity_query
    ]

    # ── Paid Model Equivalent Cost Benchmarking (INR) ──
    # Exclude cache hits from token/inference totals to prevent double-counting.
    non_cached = base_q.filter(RequestLog.cache_hit == False).all()
    total_in_tok = 0
    total_out_tok = 0
    actual_inr_total = 0.0
    actual_known_count = 0
    gpt4o_total = 0.0
    sonnet_total = 0.0
    haiku_total = 0.0
    benchmarked_count = 0

    sav_gpt4o = 0.0
    sav_sonnet = 0.0
    sav_haiku = 0.0

    by_model_map = {}
    by_comp_map = {}
    by_comp_detailed = {
        tier: {
            "complexity": tier,
            "requests": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "actual_cost_inr": 0.0,
            "benchmark_models": cost_tracker_service.get_benchmark_models_for_complexity(tier),
            "models": {},
        }
        for tier in ("SIMPLE", "MODERATE", "COMPLEX")
    }

    for row in non_cached:
        in_t = int(row.input_tokens or 0)
        out_t = int(row.output_tokens or 0)
        total_in_tok += in_t
        total_out_tok += out_t

        row_actual_known = row.actual_cost_status in ("verified_free", "verified_paid") or row.cost_inr is not None
        row_actual_inr = float(row.cost_inr or 0.0)
        if row_actual_known:
            actual_inr_total += row_actual_inr
            actual_known_count += 1

        # Complexity-specific benchmark aggregation (never mix categories)
        bd = row.benchmark_details if isinstance(row.benchmark_details, dict) else None
        if bd and bd.get("benchmarks_available") and isinstance(bd.get("benchmarks"), list):
            tier_key = (row.complexity or "MODERATE").upper()
            if tier_key in by_comp_detailed:
                tc = by_comp_detailed[tier_key]
                tc["requests"] += 1
                tc["input_tokens"] += in_t
                tc["output_tokens"] += out_t
                tc["actual_cost_inr"] += row_actual_inr
                for bm in bd["benchmarks"]:
                    mk = bm["model_key"]
                    if mk not in tc["models"]:
                        tc["models"][mk] = {
                            "model_key": mk,
                            "display_name": bm.get("display_name", mk),
                            "provider_name": bm.get("provider_name", ""),
                            "equivalent_cost_inr": 0.0,
                            "estimated_savings_inr": 0.0,
                        }
                    tc["models"][mk]["equivalent_cost_inr"] += float(bm.get("equivalent_cost_inr") or 0.0)
                    if bm.get("estimated_savings_inr") is not None:
                        tc["models"][mk]["estimated_savings_inr"] += float(bm["estimated_savings_inr"])

        has_bench = row.gpt4o_equivalent_inr is not None
        if has_bench:
            g = float(row.gpt4o_equivalent_inr or 0.0)
            s = float(row.claude_sonnet_equivalent_inr or 0.0)
            h = float(row.claude_haiku_equivalent_inr or 0.0)
            gpt4o_total += g
            sonnet_total += s
            haiku_total += h
            benchmarked_count += 1
            if row_actual_known:
                sav_gpt4o += (g - row_actual_inr)
                sav_sonnet += (s - row_actual_inr)
                sav_haiku += (h - row_actual_inr)

            for bucket_map, key in ((by_model_map, row.selected_model), (by_comp_map, row.complexity)):
                if key not in bucket_map:
                    bucket_map[key] = {
                        "name": key,
                        "requests": 0,
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "actual_cost_inr": 0.0,
                        "gpt4o_equivalent_inr": 0.0,
                        "claude_sonnet_equivalent_inr": 0.0,
                        "claude_haiku_equivalent_inr": 0.0,
                    }
                b = bucket_map[key]
                b["requests"] += 1
                b["input_tokens"] += in_t
                b["output_tokens"] += out_t
                b["actual_cost_inr"] += row_actual_inr
                b["gpt4o_equivalent_inr"] += g
                b["claude_sonnet_equivalent_inr"] += s
                b["claude_haiku_equivalent_inr"] += h

    # Finalize by_complexity_detailed lists
    for tier_key, tc in by_comp_detailed.items():
        tc["actual_cost_inr"] = round(tc["actual_cost_inr"], 4)
        tc["models"] = [
            {
                **m,
                "equivalent_cost_inr": round(m["equivalent_cost_inr"], 4),
                "estimated_savings_inr": round(m["estimated_savings_inr"], 4),
            }
            for m in tc["models"].values()
        ]

    def _round_buckets(bmap):
        return [
            {
                **v,
                "actual_cost_inr": round(v["actual_cost_inr"], 4),
                "gpt4o_equivalent_inr": round(v["gpt4o_equivalent_inr"], 4),
                "claude_sonnet_equivalent_inr": round(v["claude_sonnet_equivalent_inr"], 4),
                "claude_haiku_equivalent_inr": round(v["claude_haiku_equivalent_inr"], 4),
            }
            for v in bmap.values()
        ]

    paid_benchmark_comparison = {
        "currency_code": "INR",
        "exchange_rate": settings.USD_TO_INR_RATE,
        "exchange_rate_updated_at": settings.EXCHANGE_RATE_UPDATED_AT,
        "pricing_version": settings.BENCHMARK_PRICING_VERSION,
        "benchmark_rates_inr_per_1m": cost_tracker_service.get_benchmark_rates_inr(),
        "totals": {
            "actual_cost_inr": round(actual_inr_total, 4),
            "gpt4o_equivalent_inr": round(gpt4o_total, 4),
            "claude_sonnet_equivalent_inr": round(sonnet_total, 4),
            "claude_haiku_equivalent_inr": round(haiku_total, 4),
            "estimated_savings_vs_gpt4o_inr": round(sav_gpt4o, 4),
            "estimated_savings_vs_sonnet_inr": round(sav_sonnet, 4),
            "estimated_savings_vs_haiku_inr": round(sav_haiku, 4),
            "avg_gpt4o_equivalent_inr": round(gpt4o_total / benchmarked_count, 4) if benchmarked_count > 0 else 0.0,
            "avg_sonnet_equivalent_inr": round(sonnet_total / benchmarked_count, 4) if benchmarked_count > 0 else 0.0,
            "avg_haiku_equivalent_inr": round(haiku_total / benchmarked_count, 4) if benchmarked_count > 0 else 0.0,
            "total_input_tokens": total_in_tok,
            "total_output_tokens": total_out_tok,
            "benchmarked_requests": benchmarked_count,
            "cached_requests": cache_hits,
        },
        "by_model": _round_buckets(by_model_map),
        "by_complexity": _round_buckets(by_comp_map),
        "by_complexity_detailed": by_comp_detailed,
    }

    cache_stats = await cache_service.get_stats()

    return AnalyticsOverviewResponse(
        overview=overview,
        cost_timeline=cost_timeline,
        model_usage=model_usage,
        complexity_breakdown=complexity_breakdown,
        cache_efficiency=cache_stats,
        paid_benchmark_comparison=paid_benchmark_comparison,
    )


@router.get("/analytics/recent-requests")
async def get_recent_requests(limit: int = 20, db: Session = Depends(get_db)):
    requests = db.query(RequestLog).order_by(RequestLog.created_at.desc()).limit(limit).all()
    return requests
