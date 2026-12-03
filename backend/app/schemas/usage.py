from pydantic import BaseModel, Field, field_validator
from typing import Optional, List


class UsageLimitsConfig(BaseModel):
    daily_limit_inr: Optional[float] = Field(100.0, ge=0.0)
    monthly_limit_inr: Optional[float] = Field(1000.0, ge=0.0)
    yearly_limit_inr: Optional[float] = Field(10000.0, ge=0.0)
    exhaustion_action: str = Field("warn", description="'warn' or 'block'")

    @field_validator("exhaustion_action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        val = (v or "warn").strip().lower()
        if val not in ("warn", "block"):
            raise ValueError("exhaustion_action must be 'warn' or 'block'")
        return val


class BudgetAlert(BaseModel):
    period: str  # daily, monthly, yearly
    threshold_pct: int  # 50, 75, 90, 100
    used_pct: float
    message: str


class PeriodBudgetDetail(BaseModel):
    period: str
    configured_limit_inr: Optional[float] = None
    consumed_inr: float
    remaining_inr: Optional[float] = None
    percentage_used: float
    exhausted: bool


class BudgetStatusResponse(BaseModel):
    limits: UsageLimitsConfig
    daily: PeriodBudgetDetail
    monthly: PeriodBudgetDetail
    yearly: PeriodBudgetDetail
    alerts: List[BudgetAlert]


class UsageOverview(BaseModel):
    total_tokens: int
    input_tokens: int
    output_tokens: int
    total_requests: int
    cache_hits: int
    failed_requests: int
    actual_cost_inr: float
    unknown_cost_requests: int
    benchmark_cost_inr: float
    estimated_savings_inr: float
    remaining_budget_inr: Optional[float] = None
    configured_budget_inr: Optional[float] = None
    usage_percentage: float


class ChartBucket(BaseModel):
    label: str
    key: str
    tokens: int
    input_tokens: int
    output_tokens: int
    requests: int
    actual_cost_inr: float
    benchmark_cost_inr: float


class PeriodHighlight(BaseModel):
    highest_usage_label: Optional[str] = None
    highest_usage_tokens: int = 0
    most_used_model: Optional[str] = None
    most_used_model_requests: int = 0


class DailyPromptItem(BaseModel):
    request_id: str
    timestamp_ist: str
    prompt_preview: str
    model: str
    provider: str
    total_tokens: Optional[int] = None
    actual_cost_inr: Optional[float] = None
    cost_status: Optional[str] = None
    cache_hit: bool
    status: str


class PeriodSummary(BaseModel):
    view: str
    selected_period: str
    total_tokens: int
    input_tokens: int
    output_tokens: int
    total_requests: int
    actual_cost_inr: float
    benchmark_cost_inr: float
    estimated_savings_inr: float
    remaining_budget_inr: Optional[float] = None
    buckets: List[ChartBucket]
    highlight: PeriodHighlight
    daily_prompts: List[DailyPromptItem] = []


class ModelUsageItem(BaseModel):
    model: str
    provider: str
    requests: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    actual_cost_inr: float
    unknown_cost_requests: int
    benchmark_cost_inr: float
    estimated_savings_inr: float
    usage_percentage: float


class UsageSummaryResponse(BaseModel):
    timezone: str = "Asia/Kolkata"
    overview: UsageOverview
    period: PeriodSummary
    models: List[ModelUsageItem]
    budget: BudgetStatusResponse


class UsageHistoryItem(BaseModel):
    request_id: str
    timestamp_ist: str
    prompt_preview: str
    complexity: str
    provider: str
    model: str
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    actual_cost_inr: Optional[float] = None
    cost_status: Optional[str] = None
    benchmark_cost_inr: Optional[float] = None
    cache_hit: bool
    status: str


class UsageHistoryResponse(BaseModel):
    timezone: str = "Asia/Kolkata"
    total: int
    page: int
    page_size: int
    items: List[UsageHistoryItem]
