from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from app.database.base import get_db
from app.database.repositories import (
    ClinicianRepository,
    PostRepository,
    UserRepository,
    AnalyticsRepository,
    EmbeddingCacheRepository
)
from app.auth.security import get_current_active_user, require_role
from app.database.models import User
from app.tasks.recommendation_tasks import (
    cleanup_old_cache,
    daily_analytics_report
)

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])


@router.get("/stats/overview")
async def get_admin_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    """Get admin overview statistics"""
    user_repo = UserRepository(db)
    clinician_repo = ClinicianRepository(db)
    post_repo = PostRepository(db)
    analytics_repo = AnalyticsRepository(db)
    
    total_users = len(user_repo.get_all())
    total_clinicians = len(clinician_repo.get_all())
    total_posts = len(post_repo.get_all())
    
    stats = analytics_repo.get_recommendation_stats(days=30)
    
    return {
        "total_users": total_users,
        "total_clinicians": total_clinicians,
        "total_posts": total_posts,
        "recommendation_stats": stats
    }


@router.post("/cache/cleanup")
async def cleanup_cache(
    days: int = Query(default=90, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    """Cleanup old cache entries"""
    cache_repo = EmbeddingCacheRepository(db)
    deleted = cache_repo.cleanup_old_cache(days=days)
    return {"deleted": deleted, "days": days}


@router.post("/tasks/cache-cleanup")
async def trigger_cache_cleanup_task(
    days: int = Query(default=90, ge=1, le=365),
    current_user: User = Depends(require_role("admin"))
):
    """Trigger cache cleanup background task"""
    task = cleanup_old_cache.delay(days=days)
    return {"task_id": task.id, "status": "started"}


@router.post("/tasks/analytics-report")
async def trigger_analytics_report(
    current_user: User = Depends(require_role("admin"))
):
    """Trigger daily analytics report"""
    task = daily_analytics_report.delay()
    return {"task_id": task.id, "status": "started"}


@router.get("/users")
async def list_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=1000),
    user_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    """List all users (admin only)"""
    user_repo = UserRepository(db)
    users = user_repo.get_all(
        skip=skip,
        limit=limit,
        user_type=user_type,
        is_active=is_active
    )
    return {"users": users, "count": len(users)}


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    """Delete a user (admin only)"""
    user_repo = UserRepository(db)
    import uuid
    success = user_repo.delete(uuid.UUID(user_id))
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted"}

