from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from app.database.models import Post
from datetime import datetime, timedelta
import uuid


class PostRepository:
    """Repository for post database operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, post_data: dict) -> Post:
        """Create a new post"""
        post = Post(**post_data)
        self.db.add(post)
        self.db.commit()
        self.db.refresh(post)
        return post
    
    def get_by_id(self, post_id: uuid.UUID) -> Optional[Post]:
        """Get post by ID"""
        return self.db.query(Post).filter(Post.post_id == post_id).first()
    
    def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        is_published: Optional[bool] = None,
        content_type: Optional[str] = None,
        location: Optional[str] = None,
        tags_filter: Optional[List[str]] = None,
        clinician_id: Optional[uuid.UUID] = None
    ) -> List[Post]:
        """Get all posts with filters"""
        query = self.db.query(Post)
        
        if is_published is not None:
            query = query.filter(Post.is_published == is_published)
        
        if content_type:
            query = query.filter(Post.content_type == content_type)
        
        if location:
            query = query.filter(Post.location == location)
        
        if tags_filter:
            query = query.filter(Post.tags.overlap(tags_filter))
        
        if clinician_id:
            query = query.filter(Post.clinician_id == clinician_id)
        
        return query.order_by(desc(Post.timestamp)).offset(skip).limit(limit).all()
    
    def get_recent(self, days: int = 30, limit: int = 100) -> List[Post]:
        """Get recent posts"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        return self.db.query(Post).filter(
            and_(
                Post.is_published == True,
                Post.timestamp >= cutoff_date
            )
        ).order_by(desc(Post.timestamp)).limit(limit).all()
    
    def get_by_tags(self, tags: List[str]) -> List[Post]:
        """Get posts by tags"""
        return self.db.query(Post).filter(
            and_(
                Post.is_published == True,
                Post.tags.overlap(tags)
            )
        ).order_by(desc(Post.timestamp)).all()
    
    def get_featured(self, limit: int = 10) -> List[Post]:
        """Get featured posts"""
        return self.db.query(Post).filter(
            and_(
                Post.is_published == True,
                Post.is_featured == True
            )
        ).order_by(desc(Post.timestamp)).limit(limit).all()
    
    def search(self, search_term: str, limit: int = 50) -> List[Post]:
        """Search posts by title and content"""
        search_pattern = f'%{search_term}%'
        return self.db.query(Post).filter(
            and_(
                Post.is_published == True,
                or_(
                    Post.title.ilike(search_pattern),
                    Post.content.ilike(search_pattern),
                    func.array_to_string(Post.tags, ' ').ilike(search_pattern)
                )
            )
        ).order_by(desc(Post.timestamp)).limit(limit).all()
    
    def update(self, post_id: uuid.UUID, update_data: dict) -> Optional[Post]:
        """Update post"""
        post = self.get_by_id(post_id)
        if post:
            for key, value in update_data.items():
                setattr(post, key, value)
            post.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(post)
        return post
    
    def delete(self, post_id: uuid.UUID) -> bool:
        """Delete post"""
        post = self.get_by_id(post_id)
        if post:
            self.db.delete(post)
            self.db.commit()
            return True
        return False
    
    def increment_views(self, post_id: uuid.UUID) -> None:
        """Increment view count"""
        post = self.get_by_id(post_id)
        if post:
            post.views += 1
            self.db.commit()
    
    def increment_likes(self, post_id: uuid.UUID) -> None:
        """Increment like count"""
        post = self.get_by_id(post_id)
        if post:
            post.likes += 1
            self.db.commit()
    
    def update_engagement_score(self, post_id: uuid.UUID) -> None:
        """Calculate and update engagement score"""
        post = self.get_by_id(post_id)
        if post:
            # Weighted engagement: views (0.1), likes (0.3), shares (0.3), comments (0.3)
            post.engagement_score = (
                post.views * 0.1 +
                post.likes * 0.3 +
                post.shares * 0.3 +
                post.comments_count * 0.3
            )
            self.db.commit()

