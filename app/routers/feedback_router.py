from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from app.database.base import get_db
from app.database.models import Feedback, User
from app.database.repositories import FeedbackRepository
from app.auth.security import get_current_active_user
import uuid

router = APIRouter(prefix="/api/v1/feedback", tags=["Feedback"])


class FeedbackCreate(BaseModel):
    """Feedback creation model"""
    recommendation_type: str
    target_id: str
    rating: Optional[int] = None
    is_helpful: Optional[bool] = None
    comment: Optional[str] = None


@router.post("/")
async def create_feedback(
    feedback_data: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Submit feedback on a recommendation"""
    feedback_repo = FeedbackRepository(db)
    
    feedback = feedback_repo.create({
        "user_id": current_user.user_id,
        "recommendation_type": feedback_data.recommendation_type,
        "target_id": uuid.UUID(feedback_data.target_id),
        "rating": feedback_data.rating,
        "is_helpful": feedback_data.is_helpful,
        "comment": feedback_data.comment
    })
    
    return {
        "feedback_id": str(feedback.feedback_id),
        "message": "Feedback submitted successfully"
    }


@router.get("/my")
async def get_my_feedback(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get current user's feedback"""
    feedback_repo = FeedbackRepository(db)
    feedbacks = feedback_repo.get_by_user(current_user.user_id)
    return {"feedbacks": feedbacks}

