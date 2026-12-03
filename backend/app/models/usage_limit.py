from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class UserUsageLimit(Base):
    __tablename__ = "user_usage_limits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    daily_limit_inr = Column(Float, nullable=True, default=100.0)
    monthly_limit_inr = Column(Float, nullable=True, default=1000.0)
    yearly_limit_inr = Column(Float, nullable=True, default=10000.0)
    exhaustion_action = Column(String(20), nullable=False, default="warn")  # "warn" or "block"
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User")
