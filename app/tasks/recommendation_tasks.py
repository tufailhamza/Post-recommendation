from app.tasks.celery_app import celery_app
from app.database.base import SessionLocal
from app.database.repositories import (
    ClinicianRepository,
    PostRepository,
    AnalyticsRepository,
    EmbeddingCacheRepository
)
from app.services.clinician_service import ClinicianRecommendationService
from app.services.post_service import PostRecommendationService
from app.models.schemas import ClinicianRecommendationRequest, PostRecommendationRequest, User, UserType
from datetime import datetime
import uuid


@celery_app.task(name="process_batch_recommendations")
def process_batch_recommendations(
    user_ids: list,
    recommendation_type: str,
    query: str = None
):
    """Process batch recommendations for multiple users"""
    db = SessionLocal()
    try:
        results = []
        
        if recommendation_type == "clinician":
            service = ClinicianRecommendationService()
            clinician_repo = ClinicianRepository(db)
            clinicians = clinician_repo.get_all(is_active=True)
            
            for user_id in user_ids:
                request = ClinicianRecommendationRequest(query=query, limit=10)
                recommendations = service.get_recommendations(request, clinicians)
                results.append({
                    "user_id": user_id,
                    "recommendations": len(recommendations.recommendations)
                })
        
        elif recommendation_type == "post":
            service = PostRecommendationService()
            post_repo = PostRepository(db)
            posts = post_repo.get_all(is_published=True)
            
            for user_id in user_ids:
                # Get user preferences
                user = db.query(User).filter(User.user_id == uuid.UUID(user_id)).first()
                if user:
                    request = PostRecommendationRequest(
                        user=User(
                            user_id=str(user.user_id),
                            type=UserType(user.user_type),
                            preferences=user.preferences or [],
                            state=user.state
                        ),
                        limit=20
                    )
                    recommendations = service.get_recommendations(request, posts)
                    results.append({
                        "user_id": user_id,
                        "recommendations": len(recommendations.recommendations)
                    })
        
        return {"processed": len(results), "results": results}
    
    finally:
        db.close()


@celery_app.task(name="update_clinician_stats")
def update_clinician_stats(clinician_id: str):
    """Update clinician statistics"""
    db = SessionLocal()
    try:
        clinician_repo = ClinicianRepository(db)
        analytics_repo = AnalyticsRepository(db)
        
        clinician = clinician_repo.get_by_id(uuid.UUID(clinician_id))
        if not clinician:
            return {"error": "Clinician not found"}
        
        # Get stats from analytics
        stats = analytics_repo.get_recommendation_stats(days=30)
        
        # Update clinician metrics
        # This would update rating, total_recommendations, etc.
        
        return {"status": "updated", "clinician_id": clinician_id}
    
    finally:
        db.close()


@celery_app.task(name="update_post_engagement")
def update_post_engagement(post_id: str):
    """Update post engagement scores"""
    db = SessionLocal()
    try:
        post_repo = PostRepository(db)
        post = post_repo.get_by_id(uuid.UUID(post_id))
        
        if post:
            post_repo.update_engagement_score(post.post_id)
            return {"status": "updated", "post_id": post_id}
        
        return {"error": "Post not found"}
    
    finally:
        db.close()


@celery_app.task(name="cleanup_old_cache")
def cleanup_old_cache(days: int = 90):
    """Cleanup old embedding cache entries"""
    db = SessionLocal()
    try:
        cache_repo = EmbeddingCacheRepository(db)
        deleted = cache_repo.cleanup_old_cache(days=days)
        return {"deleted": deleted, "days": days}
    
    finally:
        db.close()


@celery_app.task(name="daily_analytics_report")
def daily_analytics_report():
    """Generate daily analytics report"""
    db = SessionLocal()
    try:
        analytics_repo = AnalyticsRepository(db)
        
        # Get various stats
        stats = analytics_repo.get_recommendation_stats(days=1)
        top_clinicians = analytics_repo.get_top_clinicians(limit=10, days=1)
        top_posts = analytics_repo.get_top_posts(limit=10, days=1)
        
        return {
            "date": datetime.utcnow().isoformat(),
            "stats": stats,
            "top_clinicians": top_clinicians,
            "top_posts": top_posts
        }
    
    finally:
        db.close()

