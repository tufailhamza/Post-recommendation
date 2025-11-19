from typing import List, Optional, Dict
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc, Integer
from app.database.models import AnalyticsEvent, RecommendationLog, Feedback
from datetime import datetime, timedelta
import uuid


class AnalyticsRepository:
    """Repository for analytics operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_event(self, event_data: dict) -> AnalyticsEvent:
        """Create analytics event"""
        event = AnalyticsEvent(**event_data)
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event
    
    def get_events(
        self,
        user_id: Optional[uuid.UUID] = None,
        event_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 1000
    ) -> List[AnalyticsEvent]:
        """Get analytics events with filters"""
        query = self.db.query(AnalyticsEvent)
        
        if user_id:
            query = query.filter(AnalyticsEvent.user_id == user_id)
        
        if event_type:
            query = query.filter(AnalyticsEvent.event_type == event_type)
        
        if start_date:
            query = query.filter(AnalyticsEvent.created_at >= start_date)
        
        if end_date:
            query = query.filter(AnalyticsEvent.created_at <= end_date)
        
        return query.order_by(desc(AnalyticsEvent.created_at)).limit(limit).all()
    
    def get_recommendation_stats(
        self,
        days: int = 30,
        recommendation_type: Optional[str] = None
    ) -> Dict:
        """Get recommendation statistics"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        query = self.db.query(RecommendationLog).filter(
            RecommendationLog.created_at >= cutoff_date
        )
        
        if recommendation_type:
            query = query.filter(RecommendationLog.recommendation_type == recommendation_type)
        
        total = query.count()
        clicked = query.filter(RecommendationLog.was_clicked == True).count()
        selected = query.filter(RecommendationLog.was_selected == True).count()
        
        avg_score = query.with_entities(func.avg(RecommendationLog.score)).scalar() or 0.0
        
        return {
            "total_recommendations": total,
            "clicked": clicked,
            "selected": selected,
            "click_through_rate": (clicked / total * 100) if total > 0 else 0.0,
            "selection_rate": (selected / total * 100) if total > 0 else 0.0,
            "average_score": float(avg_score)
        }
    
    def get_top_clinicians(self, limit: int = 10, days: int = 30) -> List[Dict]:
        """Get top recommended clinicians"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        results = self.db.query(
            RecommendationLog.clinician_id,
            func.count(RecommendationLog.log_id).label('count'),
            func.avg(RecommendationLog.score).label('avg_score'),
            func.sum(func.cast(RecommendationLog.was_clicked, Integer)).label('clicks')
        ).filter(
            and_(
                RecommendationLog.created_at >= cutoff_date,
                RecommendationLog.clinician_id.isnot(None)
            )
        ).group_by(RecommendationLog.clinician_id).order_by(desc('count')).limit(limit).all()
        
        return [
            {
                "clinician_id": str(r.clinician_id),
                "recommendation_count": r.count,
                "average_score": float(r.avg_score),
                "total_clicks": r.clicks
            }
            for r in results
        ]
    
    def get_top_posts(self, limit: int = 10, days: int = 30) -> List[Dict]:
        """Get top recommended posts"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        results = self.db.query(
            RecommendationLog.post_id,
            func.count(RecommendationLog.log_id).label('count'),
            func.avg(RecommendationLog.score).label('avg_score'),
            func.sum(func.cast(RecommendationLog.was_clicked, Integer)).label('clicks')
        ).filter(
            and_(
                RecommendationLog.created_at >= cutoff_date,
                RecommendationLog.post_id.isnot(None)
            )
        ).group_by(RecommendationLog.post_id).order_by(desc('count')).limit(limit).all()
        
        return [
            {
                "post_id": str(r.post_id),
                "recommendation_count": r.count,
                "average_score": float(r.avg_score),
                "total_clicks": r.clicks
            }
            for r in results
        ]
    
    def get_user_engagement(self, user_id: uuid.UUID, days: int = 30) -> Dict:
        """Get user engagement metrics"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        recommendations = self.db.query(RecommendationLog).filter(
            and_(
                RecommendationLog.user_id == user_id,
                RecommendationLog.created_at >= cutoff_date
            )
        ).count()
        
        clicks = self.db.query(RecommendationLog).filter(
            and_(
                RecommendationLog.user_id == user_id,
                RecommendationLog.was_clicked == True,
                RecommendationLog.created_at >= cutoff_date
            )
        ).count()
        
        feedbacks = self.db.query(Feedback).filter(
            and_(
                Feedback.user_id == user_id,
                Feedback.created_at >= cutoff_date
            )
        ).count()
        
        return {
            "recommendations_received": recommendations,
            "recommendations_clicked": clicks,
            "feedback_given": feedbacks,
            "engagement_rate": (clicks / recommendations * 100) if recommendations > 0 else 0.0
        }

