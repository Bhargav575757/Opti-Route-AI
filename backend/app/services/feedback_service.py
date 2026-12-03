from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.feedback import Feedback
from app.schemas.feedback import FeedbackCreate

class FeedbackService:
    def create_feedback(
        self, 
        db: Session, 
        feedback_in: FeedbackCreate, 
        model: Optional[str] = None, 
        complexity: Optional[str] = None, 
        quality_score: Optional[int] = None,
        user_id: Optional[int] = None
    ) -> Feedback:
        feedback = Feedback(
            request_id=feedback_in.request_id,
            user_id=user_id,
            rating=feedback_in.rating,
            comment=feedback_in.comment,
            model=model,
            complexity=complexity,
            quality_score=quality_score
        )
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
        return feedback

    def get_all_feedback(self, db: Session, limit: int = 50) -> List[Feedback]:
        return db.query(Feedback).order_by(Feedback.created_at.desc()).limit(limit).all()

feedback_service = FeedbackService()
