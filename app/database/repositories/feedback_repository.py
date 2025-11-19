from typing import List, Optional
from sqlalchemy.orm import Session
from app.database.models import Feedback
import uuid


class FeedbackRepository:
    """Repository for feedback operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, feedback_data: dict) -> Feedback:
        """Create feedback"""
        feedback = Feedback(**feedback_data)
        self.db.add(feedback)
        self.db.commit()
        self.db.refresh(feedback)
        return feedback
    
    def get_by_user(self, user_id: uuid.UUID) -> List[Feedback]:
        """Get feedback by user"""
        return self.db.query(Feedback).filter(
            Feedback.user_id == user_id
        ).all()
    
    def get_by_target(self, target_id: uuid.UUID, recommendation_type: str) -> List[Feedback]:
        """Get feedback for a specific target"""
        return self.db.query(Feedback).filter(
            Feedback.target_id == target_id,
            Feedback.recommendation_type == recommendation_type
        ).all()

