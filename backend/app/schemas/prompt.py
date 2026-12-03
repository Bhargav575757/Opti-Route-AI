from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class PromptProcessRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=50000, description="The user prompt to analyze and process")
    session_id: Optional[str] = None
    force_no_cache: Optional[bool] = False
    preferred_model: Optional[str] = None
    routing_strategy: Optional[str] = None  # cost_optimized, performance_first, balanced
    free_only: Optional[bool] = None
    override_quality_threshold: Optional[float] = None
    source: Optional[str] = "Playground Chat"
    test_status: Optional[str] = None
    client_request_key: Optional[str] = None

class NLPFeatures(BaseModel):
    length: int
    word_count: int
    estimated_tokens: int
    has_question: bool
    has_code_request: bool
    requires_reasoning: bool
    has_constraints: bool
    sentence_count: int
    keywords: List[str]

class ProcessStepDetail(BaseModel):
    step: str
    status: str  # SUCCESS, PENDING, SKIPPED, ESCALATED, CACHE HIT, CACHE MISS
    latency_ms: float
    detail: Dict[str, Any]

class PromptProcessResponse(BaseModel):
    request_id: str
    session_id: Optional[str] = None
    prompt: str
    response: str
    cache_hit: bool
    complexity: str  # SIMPLE, MODERATE, COMPLEX
    complexity_confidence: float
    nlp_features: NLPFeatures
    initial_model: str
    selected_model: str
    final_model: str
    provider: Optional[str] = "mock"
    routing_strategy: Optional[str] = "cost_optimized"
    is_mock: Optional[bool] = False
    routing_reason: str
    quality_score: float
    quality_status: str
    quality_reason: str
    is_escalated: bool
    escalation_count: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost: float
    cost_usd: float
    cost_inr: float
    cost_saved: float
    cost_saved_usd: float
    cost_saved_inr: float
    cost_status: Optional[str] = "verified_free"
    cost_display: Optional[str] = "₹0.00"
    currency_code: Optional[str] = "INR"
    benchmark_comparison: Optional[Dict[str, Any]] = None
    routing_debug: Optional[Dict[str, Any]] = None
    source: Optional[str] = "Playground Chat"
    test_status: Optional[str] = "SUCCESS"
    latency_ms: float
    pipeline_steps: List[ProcessStepDetail]
