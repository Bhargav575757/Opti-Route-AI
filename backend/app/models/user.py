from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(512), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(50), default="user", index=True)  # admin, user
    plan_tier = Column(String(50), default="free")  # free, pro, enterprise
    is_active = Column(Boolean, default=True)
    api_key = Column(String(100), unique=True, nullable=True)
    theme_preference = Column(String(20), default="dark", server_default="dark")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    chat_sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")
    request_logs = relationship("RequestLog", back_populates="user")
    feedbacks = relationship("Feedback", back_populates="user")
