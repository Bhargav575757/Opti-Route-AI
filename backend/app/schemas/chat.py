from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime

class ChatSessionCreate(BaseModel):
    title: Optional[str] = "New Conversation"
    source: Optional[str] = "Playground Chat"
    test_status: Optional[str] = None

class ChatMessageResponse(BaseModel):
    id: int
    session_id: str
    role: str
    content: str
    model: Optional[str] = None
    provider: Optional[str] = None
    complexity: Optional[str] = None
    complexity_confidence: Optional[float] = None
    routing_reason: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    cost_usd: Optional[float] = 0.0
    cost_inr: Optional[float] = 0.0
    cost_status: Optional[str] = None
    cost_display: Optional[str] = None
    benchmark_comparison: Optional[Dict[str, Any]] = None
    request_id: Optional[str] = None
    source: Optional[str] = "Playground Chat"
    test_status: Optional[str] = None
    client_request_key: Optional[str] = None
    quality_score: Optional[float] = None
    cache_hit: Optional[bool] = False
    latency_ms: Optional[float] = 0.0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ChatSessionResponse(BaseModel):
    id: int
    session_id: str
    title: str
    source: Optional[str] = "Playground Chat"
    test_status: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    messages: Optional[List[ChatMessageResponse]] = []

    model_config = ConfigDict(from_attributes=True)
