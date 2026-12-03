from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(String(255), nullable=False, default="New Conversation")
    source = Column(String(40), nullable=False, default="Playground Chat", server_default="Playground Chat")
    test_status = Column(String(30), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), ForeignKey("chat_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # "user" or "assistant"
    content = Column(Text, nullable=False)
    
    # Optional LLM Metadata for assistant messages
    model = Column(String(100), nullable=True)
    provider = Column(String(100), nullable=True)
    complexity = Column(String(50), nullable=True)
    complexity_confidence = Column(Float, nullable=True)
    routing_reason = Column(Text, nullable=True)
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    cost_usd = Column(Float, default=0.0)
    cost_inr = Column(Float, default=0.0)
    cost_status = Column(String(40), nullable=True)
    cost_display = Column(String(60), nullable=True)
    benchmark_comparison = Column(JSON, nullable=True)
    request_id = Column(String(100), nullable=True)
    source = Column(String(40), nullable=True, default="Playground Chat")
    test_status = Column(String(30), nullable=True)
    client_request_key = Column(String(100), nullable=True, index=True)
    quality_score = Column(Float, nullable=True)
    cache_hit = Column(Boolean, default=False)
    latency_ms = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("ChatSession", back_populates="messages")
