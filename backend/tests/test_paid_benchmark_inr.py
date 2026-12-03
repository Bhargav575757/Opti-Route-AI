import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.request_log import RequestLog
from app.services.cost_tracker import cost_tracker_service

client = TestClient(app)


def test_exact_token_based_inr_calculations_and_conversion():
    # Using rate 92.97: 1,000 input tokens, 2,000 output tokens
    rate = 92.97
    gpt4o = cost_tracker_service.calculate_benchmark_for_model("gpt-4o", 1000, 2000, exchange_rate=rate)
    # GPT-4o: in = 2.50 * 92.97 = 232.425 / 1M; out = 10.00 * 92.97 = 929.70 / 1M
    expected_gpt4o = round((1000 * 2.50 * rate + 2000 * 10.00 * rate) / 1_000_000.0, 6)
    assert gpt4o["equivalent_cost_inr"] == expected_gpt4o

    sonnet = cost_tracker_service.calculate_benchmark_for_model("claude-sonnet-4.6", 1000, 2000, exchange_rate=rate)
    expected_sonnet = round((1000 * 3.00 * rate + 2000 * 15.00 * rate) / 1_000_000.0, 6)
    assert sonnet["equivalent_cost_inr"] == expected_sonnet

    haiku = cost_tracker_service.calculate_benchmark_for_model("claude-haiku-4.5", 1000, 2000, exchange_rate=rate)
    expected_haiku = round((1000 * 1.00 * rate + 2000 * 5.00 * rate) / 1_000_000.0, 6)
    assert haiku["equivalent_cost_inr"] == expected_haiku

    assert sonnet["equivalent_cost_inr"] > gpt4o["equivalent_cost_inr"] > haiku["equivalent_cost_inr"]


def test_verified_free_vs_paid_provider_actual_cost_inr():
    free_cost = cost_tracker_service.calculate_cost("liquid/lfm-3-1.7b:free", 500, 500, exchange_rate=92.97)
    assert free_cost["cost_inr"] == 0.0
    assert free_cost["cost_status"] == "verified_free"
    assert free_cost["cost_display"] == "₹0.00 (Free)"

    paid_cost = cost_tracker_service.calculate_cost("qwen/qwen3.8-27b", 1000, 1000, exchange_rate=92.97)
    expected_usd = (1000 / 1000.0) * 0.0002 + (1000 / 1000.0) * 0.0005
    assert paid_cost["cost_status"] == "verified_paid"
    assert paid_cost["cost_inr"] == round(expected_usd * 92.97, 6)
    assert paid_cost["cost_display"].startswith("₹")


def test_missing_usage_and_unknown_benchmark_pricing():
    missing = cost_tracker_service.calculate_benchmarks(
        input_tokens=0, output_tokens=0, actual_cost_inr=0.0, actual_cost_status="usage_unavailable"
    )
    assert missing["benchmarks_available"] is False
    assert missing["gpt4o_equivalent_inr"] is None
    assert missing["estimated_savings_vs_gpt4o_inr"] is None

    assert cost_tracker_service.calculate_benchmark_for_model("unknown-paid-llm", 100, 100) is None


def test_savings_calculation_and_exchange_rate_update():
    b_90 = cost_tracker_service.calculate_benchmarks(
        input_tokens=1000,
        output_tokens=1000,
        actual_cost_inr=0.0,
        actual_cost_status="verified_free",
        exchange_rate=90.0,
    )
    b_95 = cost_tracker_service.calculate_benchmarks(
        input_tokens=1000,
        output_tokens=1000,
        actual_cost_inr=0.0,
        actual_cost_status="verified_free",
        exchange_rate=95.0,
    )
    b_90_map = {b["model_key"]: b for b in b_90["benchmarks"]}
    b_95_map = {b["model_key"]: b for b in b_95["benchmarks"]}
    assert b_90_map["gpt-4.1"]["estimated_savings_inr"] == b_90_map["gpt-4.1"]["equivalent_cost_inr"]
    assert b_95_map["gpt-4.1"]["equivalent_cost_inr"] > b_90_map["gpt-4.1"]["equivalent_cost_inr"]
    assert b_90["exchange_rate_used"] == 90.0
    assert b_95["exchange_rate_used"] == 95.0

    # When actual cost status is unknown, savings must NOT be calculated as verified
    unknown_actual = cost_tracker_service.calculate_benchmarks(
        input_tokens=1000,
        output_tokens=1000,
        actual_cost_inr=None,
        actual_cost_status="pricing_unavailable",
        exchange_rate=92.97,
    )
    unk_map = {b["model_key"]: b for b in unknown_actual["benchmarks"]}
    assert unk_map["gpt-4.1"]["equivalent_cost_inr"] is not None
    assert unk_map["gpt-4.1"]["estimated_savings_inr"] is None


def test_historical_exchange_rate_preserved_and_cached_comparison():
    db = SessionLocal()
    req_id = f"hist-{uuid.uuid4().hex[:8]}"
    row = RequestLog(
        request_id=req_id,
        prompt="Historical test",
        response="Historical response",
        complexity="SIMPLE",
        initial_model="@cf/openai/gpt-oss-20b",
        selected_model="@cf/openai/gpt-oss-20b",
        actual_provider="cloudflare",
        cache_hit=False,
        input_tokens=1000,
        output_tokens=1000,
        total_tokens=2000,
        cost=0.0,
        cost_usd=0.0,
        cost_inr=0.0,
        actual_cost_status="verified_free",
        gpt4o_equivalent_inr=1.0625,
        claude_sonnet_equivalent_inr=1.5300,
        claude_haiku_equivalent_inr=0.5100,
        benchmark_pricing_version="2026-01-01",
        exchange_rate_used=85.0,
        currency_code="INR",
    )
    db.add(row)
    db.commit()
    loaded = db.query(RequestLog).filter(RequestLog.request_id == req_id).first()
    assert loaded.exchange_rate_used == 85.0
    assert loaded.gpt4o_equivalent_inr == 1.0625
    db.delete(loaded)
    db.commit()

    cached_bench = cost_tracker_service.calculate_benchmarks(
        input_tokens=500,
        output_tokens=500,
        actual_cost_inr=0.0,
        actual_cost_status="verified_free",
        is_cached=True,
    )
    assert cached_bench["is_cached_comparison"] is True
    assert cached_bench["actual_cost_inr"] == 0.0


def test_analytics_overview_paid_benchmark_comparison_api():
    res = client.get("/api/v1/analytics/overview")
    assert res.status_code == 200
    data = res.json()
    pbc = data.get("paid_benchmark_comparison")
    assert pbc is not None
    assert pbc["currency_code"] == "INR"
    assert "exchange_rate" in pbc
    assert "totals" in pbc
    assert "by_model" in pbc
    assert "by_complexity" in pbc
    assert "by_complexity_detailed" in pbc
    for tier in ("SIMPLE", "MODERATE", "COMPLEX"):
        assert tier in pbc["by_complexity_detailed"]

    # Date-range filtering works
    res_filtered = client.get("/api/v1/analytics/overview?start_date=2099-01-01&end_date=2099-12-31")
    assert res_filtered.status_code == 200
    assert res_filtered.json()["overview"]["total_requests"] == 0


def test_complexity_based_benchmark_model_selection():
    s = cost_tracker_service.calculate_benchmarks(1000, 1000, 0.0, "verified_free", complexity="SIMPLE")
    m = cost_tracker_service.calculate_benchmarks(1000, 1000, 0.0, "verified_free", complexity="MODERATE")
    c = cost_tracker_service.calculate_benchmarks(1000, 1000, 0.0, "verified_free", complexity="COMPLEX")

    assert s["benchmark_models"] == ["gpt-4.1-mini", "claude-haiku-4.5", "gemini-2.5-flash"]
    assert m["benchmark_models"] == ["gpt-4.1", "claude-sonnet-4.6", "gemini-2.5-pro"]
    assert c["benchmark_models"] == ["gpt-4.1", "claude-opus-4.6", "gemini-2.5-pro"]

    # Verify exact token math for SIMPLE gpt-4.1-mini at 92.97
    rate = 92.97
    expected_mini = round((1000 * 0.40 * rate + 1000 * 1.60 * rate) / 1_000_000.0, 6)
    s_by_key = {b["model_key"]: b for b in s["benchmarks"]}
    assert s_by_key["gpt-4.1-mini"]["equivalent_cost_inr"] == expected_mini
