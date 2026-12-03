import uuid
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from app.models.chat_session import ChatSession, ChatMessage


VALID_SOURCES = {
    "playground chat": "Playground Chat",
    "ai test": "AI Test",
    "model evaluation": "Model Evaluation",
}


class ChatService:
    def normalize_source(self, source: Optional[str]) -> str:
        if not source:
            return "Playground Chat"
        cleaned = str(source).strip().lower()
        return VALID_SOURCES.get(cleaned, "Playground Chat")

    def create_session(
        self,
        db: Session,
        user_id: Optional[int] = None,
        title: str = "New Conversation",
        source: Optional[str] = "Playground Chat",
        test_status: Optional[str] = None,
    ) -> ChatSession:
        session_id = f"chat-{uuid.uuid4().hex[:12]}"
        session = ChatSession(
            session_id=session_id,
            user_id=user_id,
            title=title,
            source=self.normalize_source(source),
            test_status=test_status,
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    def get_user_sessions(
        self,
        db: Session,
        user_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[ChatSession]:
        query = db.query(ChatSession)
        if user_id is not None:
            query = query.filter(ChatSession.user_id == user_id)
        return query.order_by(ChatSession.updated_at.desc(), ChatSession.id.desc()).limit(limit).all()

    def get_session(
        self,
        db: Session,
        session_id: str,
        user_id: Optional[int] = None,
    ) -> Optional[ChatSession]:
        query = db.query(ChatSession).filter(ChatSession.session_id == session_id)
        if user_id is not None:
            query = query.filter(ChatSession.user_id == user_id)
        return query.first()

    def find_message_by_key(
        self,
        db: Session,
        client_request_key: Optional[str],
        role: str,
        user_id: Optional[int] = None,
        session_id: Optional[str] = None,
    ) -> Optional[ChatMessage]:
        if not client_request_key:
            return None
        query = (
            db.query(ChatMessage)
            .join(ChatSession, ChatMessage.session_id == ChatSession.session_id)
            .filter(
                ChatMessage.client_request_key == client_request_key,
                ChatMessage.role == role,
            )
        )
        if user_id is not None:
            query = query.filter(ChatSession.user_id == user_id)
        if session_id is not None:
            query = query.filter(ChatMessage.session_id == session_id)
        return query.first()

    def add_message(
        self,
        db: Session,
        session_id: str,
        role: str,
        content: str,
        model: Optional[str] = None,
        provider: Optional[str] = None,
        complexity: Optional[str] = None,
        complexity_confidence: Optional[float] = None,
        routing_reason: Optional[str] = None,
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None,
        total_tokens: Optional[int] = None,
        cost_usd: float = 0.0,
        cost_inr: float = 0.0,
        cost_status: Optional[str] = None,
        cost_display: Optional[str] = None,
        benchmark_comparison: Optional[Dict[str, Any]] = None,
        request_id: Optional[str] = None,
        source: Optional[str] = "Playground Chat",
        test_status: Optional[str] = None,
        client_request_key: Optional[str] = None,
        quality_score: Optional[float] = None,
        cache_hit: bool = False,
        latency_ms: float = 0.0,
        user_id: Optional[int] = None,
    ) -> ChatMessage:
        normalized_source = self.normalize_source(source)

        # Deduplicate retries/refreshes using client_request_key or request_id
        if client_request_key:
            existing = self.find_message_by_key(
                db, client_request_key=client_request_key, role=role, user_id=user_id
            )
            if existing:
                return existing
        if request_id and role == "assistant":
            existing_req = (
                db.query(ChatMessage)
                .filter(
                    ChatMessage.session_id == session_id,
                    ChatMessage.request_id == request_id,
                    ChatMessage.role == "assistant",
                )
                .first()
            )
            if existing_req:
                return existing_req

        session = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
        if not session:
            session = self.create_session(
                db,
                user_id=user_id,
                title=content[:35] + ("..." if len(content) > 35 else ""),
                source=normalized_source,
                test_status=test_status,
            )
        elif session.user_id is None and user_id is not None:
            session.user_id = user_id

        if test_status:
            session.test_status = test_status

        # Auto-update session title if it's still the default
        if session.title == "New Conversation" and role == "user":
            clean_title = content.strip().splitlines()[0]
            session.title = clean_title[:40] + ("..." if len(clean_title) > 40 else "")

        session.updated_at = func.now()

        msg = ChatMessage(
            session_id=session.session_id,
            role=role,
            content=content,
            model=model,
            provider=provider,
            complexity=complexity,
            complexity_confidence=complexity_confidence,
            routing_reason=routing_reason,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            cost_usd=cost_usd,
            cost_inr=cost_inr,
            cost_status=cost_status,
            cost_display=cost_display,
            benchmark_comparison=benchmark_comparison,
            request_id=request_id,
            source=normalized_source,
            test_status=test_status,
            client_request_key=client_request_key,
            quality_score=quality_score,
            cache_hit=cache_hit,
            latency_ms=latency_ms,
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return msg

    def delete_session(
        self,
        db: Session,
        session_id: str,
        user_id: Optional[int] = None,
    ) -> bool:
        session = self.get_session(db, session_id, user_id=user_id)
        if session:
            db.delete(session)
            db.commit()
            return True
        return False


chat_service = ChatService()
