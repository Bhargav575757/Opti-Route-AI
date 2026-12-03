from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class OverviewStats(BaseModel):
    total_requests: int
    total_cost: float
    total_cost_inr: Optional[float] = 0.0
    cost_saved: float
    cost_saved_inr: Optional[float] = 0.0
    cache_hit_rate: float
    avg_latency_ms: float
    avg_quality_score: float

class CostChartPoint(BaseModel):
    date: str
    actual_cost: float
    actual_cost_inr: Optional[float] = 0.0
    saved_cost: float
    saved_cost_inr: Optional[float] = 0.0

class UsageDistribution(BaseModel):
    name: str
    value: int
    percentage: float

class AnalyticsOverviewResponse(BaseModel):
    overview: OverviewStats
    cost_timeline: List[CostChartPoint]
    model_usage: List[UsageDistribution]
    complexity_breakdown: List[UsageDistribution]
    cache_efficiency: Dict[str, Any]
    paid_benchmark_comparison: Optional[Dict[str, Any]] = None
