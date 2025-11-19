import time
from datetime import datetime
from typing import List, Dict
from app.models.schemas import (
    Post,
    User,
    PostRecommendationRequest,
    PostRecommendationResponse,
    RankedPost
)
from app.utils.scoring import get_scoring_service
from app.utils.embeddings import get_embedding_service


class PostRecommendationService:
    """Service for generating post recommendations"""
    
    def __init__(self):
        self.scoring_service = get_scoring_service()
        self.embedding_service = get_embedding_service()
    
    async def get_recommendations(
        self,
        request: PostRecommendationRequest,
        posts: List[Post]
    ) -> PostRecommendationResponse:
        """
        Get ranked post recommendations for a user
        
        Args:
            request: Recommendation request with user info
            posts: List of all available posts
            
        Returns:
            Ranked list of posts with scores
        """
        start_time = time.time()
        now = datetime.now()
        
        # Pre-compute user preference embedding if caretaker
        query_embedding = None
        if request.user.type == "caretaker" and request.user.preferences:
            preference_text = " ".join(request.user.preferences)
            query_embedding = await self.embedding_service.get_embedding(preference_text)
        
        # Calculate scores for all posts
        ranked_posts = []
        for post in posts:
            score_components = await self.scoring_service.calculate_post_score(
                post=post,
                user=request.user,
                preference_mappings=request.preference_mappings,
                now=now,
                query_embedding=query_embedding
            )
            
            ranked_post = RankedPost(
                post=post,
                **score_components
            )
            ranked_posts.append(ranked_post)
        
        # Sort by score (descending) for caretakers, by timestamp for clinicians
        if request.user.type == "caretaker":
            ranked_posts.sort(key=lambda x: x.score, reverse=True)
        else:
            # Clinicians see posts in reverse chronological order
            ranked_posts.sort(key=lambda x: x.post.timestamp, reverse=True)
        
        # Apply limit
        recommendations = ranked_posts[:request.limit]
        
        processing_time = (time.time() - start_time) * 1000  # Convert to ms
        
        return PostRecommendationResponse(
            user=request.user,
            recommendations=recommendations,
            total_posts=len(posts),
            processing_time_ms=processing_time
        )

