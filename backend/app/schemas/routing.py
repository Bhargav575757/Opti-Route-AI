from pydantic import BaseModel, Field
from typing import Optional

class RoutingTestRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="Prompt text to analyze and test routing")
    strategy: Optional[str] = Field(None, description="cost_optimized, performance_first, balanced")
    preferred_model: Optional[str] = None
    save_to_history: Optional[bool] = False
    session_id: Optional[str] = None
    source: Optional[str] = "Model Evaluation"
    client_request_key: Optional[str] = None

class RoutingTestResponse(BaseModel):
    prompt: str
    complexity: str
    confidence: float
    selected_model: str
    provider: str
    strategy: str
    reasoning: str
    estimated_cost: float
    estimated_cost_inr: float
    expected_latency_ms: float
    capability_match: float
    session_id: Optional[str] = None
    request_id: Optional[str] = None
    source: Optional[str] = "Model Evaluation"
    test_status: Optional[str] = "EVALUATED"
