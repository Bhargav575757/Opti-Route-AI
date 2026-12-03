from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class FeedbackCreate(BaseModel):
    request_id: str
    rating: int  # +1 or -1
    comment: Optional[str] = None

class FeedbackResponse(BaseModel):
    id: int
    request_id: str
    rating: int
    comment: Optional[str] = None
    model: Optional[str] = None
    complexity: Optional[str] = None
    quality_score: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
