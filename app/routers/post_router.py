from fastapi import APIRouter, HTTPException, Depends
from typing import List
from app.models.schemas import (
    Post,
    PostRecommendationRequest,
    PostRecommendationResponse
)
from app.services.post_service import PostRecommendationService

router = APIRouter(prefix="/api/v1/posts", tags=["Post Recommendations"])


# In-memory storage (replace with database in production)
_posts_db: List[Post] = []


def get_post_service() -> PostRecommendationService:
    """Dependency injection for post service"""
    return PostRecommendationService()


@router.post("/recommendations", response_model=PostRecommendationResponse)
async def get_post_recommendations(
    request: PostRecommendationRequest,
    service: PostRecommendationService = Depends(get_post_service)
):
    """
    Get ranked post recommendations for a user.
    
    For caretakers, uses OpenAI embeddings and considers:
    - Content preferences (semantic matching)
    - Clinician expertise alignment
    - Location relevance
    - Content format (video > image > text)
    - Recency
    
    For clinicians, returns posts in reverse chronological order.
    """
    if not _posts_db:
        raise HTTPException(
            status_code=404,
            detail="No posts available. Please add posts first."
        )
    
    return await service.get_recommendations(request, _posts_db)


@router.post("/", response_model=Post)
async def create_post(post: Post):
    """Add a new post to the system"""
    _posts_db.append(post)
    return post


@router.get("/", response_model=List[Post])
async def list_posts():
    """List all posts"""
    return _posts_db


@router.get("/{post_id}", response_model=Post)
async def get_post(post_id: str):
    """Get a specific post by ID"""
    for post in _posts_db:
        if post.post_id == post_id:
            return post
    raise HTTPException(status_code=404, detail="Post not found")


@router.delete("/{post_id}")
async def delete_post(post_id: str):
    """Delete a post"""
    global _posts_db
    _posts_db = [p for p in _posts_db if p.post_id != post_id]
    return {"message": "Post deleted"}

