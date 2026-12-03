import calendar
from collections import defaultdict
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple
from zoneinfo import ZoneInfo
from sqlalchemy.orm import Session

from app.models.request_log import RequestLog
from app.models.usage_limit import UserUsageLimit
from app.schemas.usage import (
    UsageLimitsConfig,
    BudgetAlert,
    PeriodBudgetDetail,
    BudgetStatusResponse,
    UsageOverview,
    ChartBucket,
    PeriodHighlight,
    DailyPromptItem,
    PeriodSummary,
    ModelUsageItem,
    UsageSummaryResponse,
    UsageHistoryItem,
    UsageHistoryResponse,
)

IST = ZoneInfo("Asia/Kolkata")
ALERT_THRESHOLDS = [50, 75, 90, 100]
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def to_ist(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST)


def _is_failed(log: RequestLog) -> bool:
    return (log.quality_status or "").upper() == "FAIL" or (log.actual_cost_status or "") == "failed"


def _is_cost_unavailable(log: RequestLog) -> bool:
    if _is_failed(log):
        return True
    return (log.actual_cost_status or "") in ("pricing_unavailable", "usage_unavailable")


def _extract_benchmark_inr(log: RequestLog) -> Optional[float]:
    if log.cache_hit or _is_failed(log):
        return 0.0 if log.cache_hit else None
    details = log.benchmark_details if isinstance(log.benchmark_details, dict) else {}
    primary = details.get("primary_benchmark")
    if isinstance(primary, dict) and primary.get("equivalent_cost_inr") is not None:
        return float(primary["equivalent_cost_inr"])
    benchmarks = details.get("benchmarks")
    if isinstance(benchmarks, list) and len(benchmarks) > 0:
        vals = [float(b["equivalent_cost_inr"]) for b in benchmarks if b.get("equivalent_cost_inr") is not None]
        if vals:
            return max(vals)
    # Fallback to legacy benchmark columns
    legacy = [
        v for v in (log.gpt4o_equivalent_inr, log.claude_sonnet_equivalent_inr, log.claude_haiku_equivalent_inr)
        if v is not None
    ]
    return max(float(v) for v in legacy) if legacy else None


def _extract_actual_inr(log: RequestLog) -> Optional[float]:
    if log.cache_hit:
        return 0.0
    if _is_cost_unavailable(log):
        return None
    return float(log.cost_inr or 0.0)


def _extract_tokens(log: RequestLog) -> Tuple[Optional[int], Optional[int], Optional[int]]:
    if _is_failed(log):
        return None, None, None
    if log.cache_hit:
        return 0, 0, 0
    inp = int(log.input_tokens or 0)
    out = int(log.output_tokens or 0)
    tot = int(log.total_tokens if log.total_tokens is not None else (inp + out))
    return inp, out, tot


class UsageService:
    def get_or_create_limits(self, db: Session, user_id: int) -> UserUsageLimit:
        row = db.query(UserUsageLimit).filter(UserUsageLimit.user_id == user_id).first()
        if not row:
            row = UserUsageLimit(
                user_id=user_id,
                daily_limit_inr=100.0,
                monthly_limit_inr=1000.0,
                yearly_limit_inr=10000.0,
                exhaustion_action="warn",
            )
            db.add(row)
            db.commit()
            db.refresh(row)
        return row

    def update_limits(self, db: Session, user_id: int, payload: UsageLimitsConfig) -> UserUsageLimit:
        row = self.get_or_create_limits(db, user_id)
        row.daily_limit_inr = payload.daily_limit_inr
        row.monthly_limit_inr = payload.monthly_limit_inr
        row.yearly_limit_inr = payload.yearly_limit_inr
        row.exhaustion_action = payload.exhaustion_action
        db.commit()
        db.refresh(row)
        return row

    def _compute_budget_status(
        self,
        limits_row: UserUsageLimit,
        logs_with_ist: List[Tuple[RequestLog, datetime]],
        now_ist: datetime,
    ) -> BudgetStatusResponse:
        today_str = now_ist.strftime("%Y-%m-%d")
        month_str = now_ist.strftime("%Y-%m")
        year_str = now_ist.strftime("%Y")

        daily_spent = 0.0
        monthly_spent = 0.0
        yearly_spent = 0.0

        for log, dt_ist in logs_with_ist:
            act = _extract_actual_inr(log)
            if act is None:
                continue
            d_str = dt_ist.strftime("%Y-%m-%d")
            m_str = dt_ist.strftime("%Y-%m")
            y_str = dt_ist.strftime("%Y")
            if d_str == today_str:
                daily_spent += act
            if m_str == month_str:
                monthly_spent += act
            if y_str == year_str:
                yearly_spent += act

        def build_detail(period: str, limit_val: Optional[float], spent: float) -> PeriodBudgetDetail:
            spent_r = round(spent, 4)
            if limit_val is None or limit_val <= 0:
                return PeriodBudgetDetail(
                    period=period,
                    configured_limit_inr=limit_val,
                    consumed_inr=spent_r,
                    remaining_inr=None,
                    percentage_used=0.0,
                    exhausted=False,
                )
            pct = round((spent / limit_val) * 100.0, 2)
            rem = round(max(0.0, limit_val - spent), 4)
            return PeriodBudgetDetail(
                period=period,
                configured_limit_inr=round(float(limit_val), 2),
                consumed_inr=spent_r,
                remaining_inr=rem,
                percentage_used=pct,
                exhausted=spent >= limit_val,
            )

        daily_det = build_detail("daily", limits_row.daily_limit_inr, daily_spent)
        monthly_det = build_detail("monthly", limits_row.monthly_limit_inr, monthly_spent)
        yearly_det = build_detail("yearly", limits_row.yearly_limit_inr, yearly_spent)

        alerts: List[BudgetAlert] = []
        for det in (daily_det, monthly_det, yearly_det):
            if det.configured_limit_inr and det.configured_limit_inr > 0:
                highest_crossed = max((t for t in ALERT_THRESHOLDS if det.percentage_used >= t), default=None)
                if highest_crossed is not None:
                    alerts.append(
                        BudgetAlert(
                            period=det.period,
                            threshold_pct=highest_crossed,
                            used_pct=det.percentage_used,
                            message=(
                                f"{det.period.capitalize()} budget reached {det.percentage_used:.1f}% "
                                f"(₹{det.consumed_inr:.2f} / ₹{det.configured_limit_inr:.2f})"
                            ),
                        )
                    )

        return BudgetStatusResponse(
            limits=UsageLimitsConfig(
                daily_limit_inr=limits_row.daily_limit_inr,
                monthly_limit_inr=limits_row.monthly_limit_inr,
                yearly_limit_inr=limits_row.yearly_limit_inr,
                exhaustion_action=limits_row.exhaustion_action or "warn",
            ),
            daily=daily_det,
            monthly=monthly_det,
            yearly=yearly_det,
            alerts=alerts,
        )

    def check_budget_before_request(self, db: Session, user_id: int) -> Tuple[bool, Optional[str]]:
        """
        Returns (allowed, warning_or_error_message).
        Only blocks when user explicitly configured exhaustion_action == 'block'.
        """
        limits_row = self.get_or_create_limits(db, user_id)
        now_ist = datetime.now(IST)
        raw_logs = db.query(RequestLog).filter(RequestLog.user_id == user_id).all()
        logs_with_ist = [(lg, to_ist(lg.created_at)) for lg in raw_logs if lg.created_at is not None]
        status = self._compute_budget_status(limits_row, logs_with_ist, now_ist)

        exhausted_periods = [d.period for d in (status.daily, status.monthly, status.yearly) if d.exhausted]
        if not exhausted_periods:
            return True, None

        msg = f"Usage budget exhausted ({', '.join(exhausted_periods)} limit reached)."
        if (limits_row.exhaustion_action or "warn").lower() == "block":
            return False, f"{msg} Requests are blocked per your Usage & Limits setting."
        return True, f"{msg} Allowed with warning per your Usage & Limits setting."

    def get_summary(
        self,
        db: Session,
        user_id: int,
        view: str = "daily",
        selected_date: Optional[str] = None,
        selected_month: Optional[str] = None,
        selected_year: Optional[str] = None,
        sort_by: str = "highest_usage",
    ) -> UsageSummaryResponse:
        now_ist = datetime.now(IST)
        target_date = selected_date or now_ist.strftime("%Y-%m-%d")
        target_month = selected_month or now_ist.strftime("%Y-%m")
        target_year = selected_year or now_ist.strftime("%Y")

        raw_logs = (
            db.query(RequestLog)
            .filter(RequestLog.user_id == user_id)
            .order_by(RequestLog.created_at.desc())
            .all()
        )
        logs_with_ist: List[Tuple[RequestLog, datetime]] = []
        for lg in raw_logs:
            dt_ist = to_ist(lg.created_at) or now_ist
            logs_with_ist.append((lg, dt_ist))

        limits_row = self.get_or_create_limits(db, user_id)
        budget_status = self._compute_budget_status(limits_row, logs_with_ist, now_ist)

        # Filter logs for selected view & period
        view_norm = (view or "daily").lower()
        if view_norm not in ("daily", "monthly", "yearly"):
            view_norm = "daily"

        period_logs: List[Tuple[RequestLog, datetime]] = []
        if view_norm == "daily":
            selected_period = target_date
            period_logs = [(lg, dt) for lg, dt in logs_with_ist if dt.strftime("%Y-%m-%d") == target_date]
            period_budget = budget_status.daily
        elif view_norm == "monthly":
            selected_period = target_month
            period_logs = [(lg, dt) for lg, dt in logs_with_ist if dt.strftime("%Y-%m") == target_month]
            period_budget = budget_status.monthly
        else:
            selected_period = target_year
            period_logs = [(lg, dt) for lg, dt in logs_with_ist if dt.strftime("%Y") == target_year]
            period_budget = budget_status.yearly

        # Aggregate overview across selected period
        total_in = 0
        total_out = 0
        total_tok = 0
        total_reqs = len(period_logs)
        cache_hits = 0
        failed_reqs = 0
        actual_cost_sum = 0.0
        unknown_cost_count = 0
        benchmark_sum = 0.0
        savings_sum = 0.0

        # Buckets
        bucket_map: Dict[str, Dict[str, Any]] = {}
        if view_norm == "daily":
            for h in range(24):
                k = f"{h:02d}"
                bucket_map[k] = {
                    "label": f"{k}:00",
                    "key": k,
                    "tokens": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "requests": 0,
                    "actual_cost_inr": 0.0,
                    "benchmark_cost_inr": 0.0,
                }
        elif view_norm == "monthly":
            try:
                y_i, m_i = int(target_month[:4]), int(target_month[5:7])
                days_in_m = calendar.monthrange(y_i, m_i)[1]
            except Exception:
                days_in_m = 30
            for d in range(1, days_in_m + 1):
                k = f"{d:02d}"
                bucket_map[k] = {
                    "label": f"{d}",
                    "key": k,
                    "tokens": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "requests": 0,
                    "actual_cost_inr": 0.0,
                    "benchmark_cost_inr": 0.0,
                }
        else:
            for m_idx, m_name in enumerate(MONTH_NAMES, start=1):
                k = f"{m_idx:02d}"
                bucket_map[k] = {
                    "label": m_name,
                    "key": k,
                    "tokens": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "requests": 0,
                    "actual_cost_inr": 0.0,
                    "benchmark_cost_inr": 0.0,
                }

        model_agg: Dict[Tuple[str, str], Dict[str, Any]] = defaultdict(lambda: {
            "requests": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "actual_cost_inr": 0.0,
            "unknown_cost_requests": 0,
            "benchmark_cost_inr": 0.0,
            "estimated_savings_inr": 0.0,
        })
        model_req_counts: Dict[str, int] = defaultdict(int)
        daily_prompts: List[DailyPromptItem] = []

        for lg, dt_ist in period_logs:
            if lg.cache_hit:
                cache_hits += 1
            if _is_failed(lg):
                failed_reqs += 1

            inp, out, tot = _extract_tokens(lg)
            act = _extract_actual_inr(lg)
            bench = _extract_benchmark_inr(lg)

            if inp is not None:
                total_in += inp
            if out is not None:
                total_out += out
            if tot is not None:
                total_tok += tot

            if act is None:
                unknown_cost_count += 1
            else:
                actual_cost_sum += act

            if bench is not None:
                benchmark_sum += bench
                if act is not None and not lg.cache_hit:
                    savings_sum += max(0.0, bench - act)

            # Bucket assignment
            if view_norm == "daily":
                b_key = dt_ist.strftime("%H")
            elif view_norm == "monthly":
                b_key = dt_ist.strftime("%d")
            else:
                b_key = dt_ist.strftime("%m")

            if b_key in bucket_map:
                b = bucket_map[b_key]
                b["requests"] += 1
                b["tokens"] += tot or 0
                b["input_tokens"] += inp or 0
                b["output_tokens"] += out or 0
                if act is not None:
                    b["actual_cost_inr"] += act
                if bench is not None:
                    b["benchmark_cost_inr"] += bench

            # Model aggregation
            prov = lg.actual_provider or ("cache" if lg.cache_hit else "unknown")
            mod = lg.selected_model or "unknown"
            m_entry = model_agg[(mod, prov)]
            m_entry["requests"] += 1
            m_entry["input_tokens"] += inp or 0
            m_entry["output_tokens"] += out or 0
            m_entry["total_tokens"] += tot or 0
            if act is None:
                m_entry["unknown_cost_requests"] += 1
            else:
                m_entry["actual_cost_inr"] += act
            if bench is not None:
                m_entry["benchmark_cost_inr"] += bench
                if act is not None and not lg.cache_hit:
                    m_entry["estimated_savings_inr"] += max(0.0, bench - act)

            model_req_counts[mod] += 1

            if view_norm == "daily" and len(daily_prompts) < 50:
                p_txt = (lg.prompt or "").strip()
                daily_prompts.append(
                    DailyPromptItem(
                        request_id=lg.request_id,
                        timestamp_ist=dt_ist.strftime("%Y-%m-%d %H:%M:%S IST"),
                        prompt_preview=p_txt[:100] + ("..." if len(p_txt) > 100 else ""),
                        model=mod,
                        provider=prov,
                        total_tokens=tot,
                        actual_cost_inr=round(act, 4) if act is not None else None,
                        cost_status=lg.actual_cost_status,
                        cache_hit=bool(lg.cache_hit),
                        status="FAILED" if _is_failed(lg) else ("CACHED" if lg.cache_hit else "SUCCESS"),
                    )
                )

        buckets = [
            ChartBucket(
                label=v["label"],
                key=v["key"],
                tokens=v["tokens"],
                input_tokens=v["input_tokens"],
                output_tokens=v["output_tokens"],
                requests=v["requests"],
                actual_cost_inr=round(v["actual_cost_inr"], 4),
                benchmark_cost_inr=round(v["benchmark_cost_inr"], 4),
            )
            for v in bucket_map.values()
        ]

        # Highlight (highest usage bucket & most-used model)
        top_bucket = max(buckets, key=lambda b: (b.tokens, b.requests), default=None)
        top_model_name = max(model_req_counts.items(), key=lambda x: x[1])[0] if model_req_counts else None
        top_model_reqs = model_req_counts[top_model_name] if top_model_name else 0

        highlight = PeriodHighlight(
            highest_usage_label=top_bucket.label if (top_bucket and (top_bucket.tokens > 0 or top_bucket.requests > 0)) else None,
            highest_usage_tokens=top_bucket.tokens if top_bucket else 0,
            most_used_model=top_model_name,
            most_used_model_requests=top_model_reqs,
        )

        # Model-wise breakdown
        model_items: List[ModelUsageItem] = []
        for (mod, prov), stats in model_agg.items():
            if total_tok > 0:
                pct = round((stats["total_tokens"] / total_tok) * 100.0, 1)
            elif total_reqs > 0:
                pct = round((stats["requests"] / total_reqs) * 100.0, 1)
            else:
                pct = 0.0

            model_items.append(
                ModelUsageItem(
                    model=mod,
                    provider=prov,
                    requests=stats["requests"],
                    input_tokens=stats["input_tokens"],
                    output_tokens=stats["output_tokens"],
                    total_tokens=stats["total_tokens"],
                    actual_cost_inr=round(stats["actual_cost_inr"], 4),
                    unknown_cost_requests=stats["unknown_cost_requests"],
                    benchmark_cost_inr=round(stats["benchmark_cost_inr"], 4),
                    estimated_savings_inr=round(stats["estimated_savings_inr"], 4),
                    usage_percentage=pct,
                )
            )

        if sort_by == "most_requests":
            model_items.sort(key=lambda m: (m.requests, m.total_tokens), reverse=True)
        elif sort_by == "highest_cost":
            model_items.sort(key=lambda m: (m.actual_cost_inr, m.benchmark_cost_inr, m.total_tokens), reverse=True)
        else:
            model_items.sort(key=lambda m: (m.total_tokens, m.requests), reverse=True)

        # Period-specific remaining budget
        if period_budget.configured_limit_inr and period_budget.configured_limit_inr > 0:
            rem_period = round(max(0.0, period_budget.configured_limit_inr - actual_cost_sum), 4)
            pct_period = round((actual_cost_sum / period_budget.configured_limit_inr) * 100.0, 2)
        else:
            rem_period = None
            pct_period = 0.0

        overview = UsageOverview(
            total_tokens=total_tok,
            input_tokens=total_in,
            output_tokens=total_out,
            total_requests=total_reqs,
            cache_hits=cache_hits,
            failed_requests=failed_reqs,
            actual_cost_inr=round(actual_cost_sum, 4),
            unknown_cost_requests=unknown_cost_count,
            benchmark_cost_inr=round(benchmark_sum, 4),
            estimated_savings_inr=round(savings_sum, 4),
            remaining_budget_inr=rem_period,
            configured_budget_inr=period_budget.configured_limit_inr,
            usage_percentage=pct_period,
        )

        period_summary = PeriodSummary(
            view=view_norm,
            selected_period=selected_period,
            total_tokens=total_tok,
            input_tokens=total_in,
            output_tokens=total_out,
            total_requests=total_reqs,
            actual_cost_inr=round(actual_cost_sum, 4),
            benchmark_cost_inr=round(benchmark_sum, 4),
            estimated_savings_inr=round(savings_sum, 4),
            remaining_budget_inr=rem_period,
            buckets=buckets,
            highlight=highlight,
            daily_prompts=daily_prompts,
        )

        return UsageSummaryResponse(
            timezone="Asia/Kolkata",
            overview=overview,
            period=period_summary,
            models=model_items,
            budget=budget_status,
        )

    def get_history(
        self,
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 15,
        search: Optional[str] = None,
        provider: Optional[str] = None,
        complexity: Optional[str] = None,
        cache_status: Optional[str] = None,
        status: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> UsageHistoryResponse:
        now_ist = datetime.now(IST)
        raw_logs = (
            db.query(RequestLog)
            .filter(RequestLog.user_id == user_id)
            .order_by(RequestLog.created_at.desc())
            .all()
        )

        search_q = (search or "").strip().lower()
        prov_q = (provider or "").strip().lower()
        comp_q = (complexity or "").strip().upper()
        cache_q = (cache_status or "").strip().lower()
        stat_q = (status or "").strip().lower()

        filtered: List[Tuple[RequestLog, datetime]] = []
        for lg in raw_logs:
            dt_ist = to_ist(lg.created_at) or now_ist
            d_str = dt_ist.strftime("%Y-%m-%d")
            if start_date and d_str < start_date:
                continue
            if end_date and d_str > end_date:
                continue
            if search_q:
                hay = f"{lg.prompt or ''} {lg.selected_model or ''} {lg.actual_provider or ''}".lower()
                if search_q not in hay:
                    continue
            if prov_q and prov_q != "all":
                lg_prov = (lg.actual_provider or ("cache" if lg.cache_hit else "unknown")).lower()
                if lg_prov != prov_q:
                    continue
            if comp_q and comp_q != "ALL":
                if (lg.complexity or "").upper() != comp_q:
                    continue
            if cache_q == "hit" and not lg.cache_hit:
                continue
            if cache_q == "miss" and lg.cache_hit:
                continue
            lg_failed = _is_failed(lg)
            if stat_q == "failed" and not lg_failed:
                continue
            if stat_q == "success" and lg_failed:
                continue
            filtered.append((lg, dt_ist))

        total = len(filtered)
        start_idx = max(0, (page - 1) * page_size)
        page_slice = filtered[start_idx: start_idx + page_size]

        items: List[UsageHistoryItem] = []
        for lg, dt_ist in page_slice:
            inp, out, tot = _extract_tokens(lg)
            act = _extract_actual_inr(lg)
            bench = _extract_benchmark_inr(lg)
            p_txt = (lg.prompt or "").strip()
            items.append(
                UsageHistoryItem(
                    request_id=lg.request_id,
                    timestamp_ist=dt_ist.strftime("%Y-%m-%d %H:%M:%S IST"),
                    prompt_preview=p_txt[:120] + ("..." if len(p_txt) > 120 else ""),
                    complexity=lg.complexity or "SIMPLE",
                    provider=lg.actual_provider or ("cache" if lg.cache_hit else "unknown"),
                    model=lg.selected_model or "unknown",
                    input_tokens=inp,
                    output_tokens=out,
                    total_tokens=tot,
                    actual_cost_inr=round(act, 4) if act is not None else None,
                    cost_status=lg.actual_cost_status,
                    benchmark_cost_inr=round(bench, 4) if bench is not None else None,
                    cache_hit=bool(lg.cache_hit),
                    status="FAILED" if _is_failed(lg) else ("CACHED" if lg.cache_hit else "SUCCESS"),
                )
            )

        return UsageHistoryResponse(
            timezone="Asia/Kolkata",
            total=total,
            page=page,
            page_size=page_size,
            items=items,
        )


usage_service = UsageService()
