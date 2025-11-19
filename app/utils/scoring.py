from math import exp
from datetime import datetime
from typing import List, Dict, Optional
from app.models.schemas import ClinicianProfile, Post, User
from app.config import settings
from app.utils.embeddings import get_embedding_service
from app.utils.regions import is_in_same_region


class ScoringService:
    """Service for calculating recommendation scores"""
    
    def __init__(self):
        self.embedding_service = get_embedding_service()
    
    async def calculate_clinician_score(
        self,
        clinician: ClinicianProfile,
        user_query: str,
        query_embedding: Optional[List[float]] = None
    ) -> Dict[str, float]:
        """
        Calculate clinician recommendation score using embeddings
        
        Returns dict with all score components
        """
        # Get query embedding if not provided
        if query_embedding is None:
            query_embedding = await self.embedding_service.get_embedding(user_query)
        
        # 1. Relevance Score (R) - Using embeddings
        # Combine expertise areas and post tags for semantic matching
        expertise_text = " ".join(clinician.areas_of_expertise)
        tags_text = " ".join(clinician.post_tags)
        
        # Calculate semantic similarity for expertise
        if expertise_text:
            expertise_embeddings = await self.embedding_service.get_embeddings_batch(
                clinician.areas_of_expertise
            )
            expertise_similarities = [
                self.embedding_service.cosine_similarity(query_embedding, emb)
                for emb in expertise_embeddings
            ]
            R_exp = max(expertise_similarities) if expertise_similarities else 0.0
        else:
            R_exp = 0.0
        
        # Calculate semantic similarity for tags
        if tags_text and clinician.post_tags:
            tag_embeddings = await self.embedding_service.get_embeddings_batch(
                clinician.post_tags[:10]  # Limit to avoid too many API calls
            )
            tag_similarities = [
                self.embedding_service.cosine_similarity(query_embedding, emb)
                for emb in tag_embeddings
            ]
            R_tags = max(tag_similarities) if tag_similarities else 0.0
        else:
            R_tags = 0.0
        
        # Overall semantic similarity (for reporting)
        combined_text = f"{expertise_text} {tags_text}".strip()
        if combined_text:
            combined_embedding = await self.embedding_service.get_embedding(combined_text)
            semantic_similarity = self.embedding_service.cosine_similarity(
                query_embedding, combined_embedding
            )
        else:
            semantic_similarity = 0.0
        
        # Weighted Relevance Score
        R = (settings.clinician_expertise_weight * R_exp) + (settings.clinician_tags_weight * R_tags)
        
        # 2. Activity & Responsiveness Score (A)
        # Login Recency (A_login)
        days_since_login = (datetime.now() - clinician.last_login_timestamp).days
        A_login = exp(-settings.clinician_login_decay_lambda * days_since_login)
        
        # Response Time (A_resp)
        avg_response_time = min(
            clinician.avg_response_time_hours,
            settings.clinician_max_response_hours
        )
        A_resp = max(0.0, 1.0 - (avg_response_time / settings.clinician_max_response_hours))
        
        # Weighted Activity Score
        A = (settings.clinician_login_weight * A_login) + (settings.clinician_response_weight * A_resp)
        
        # Final Weighted Score
        final_score = (settings.clinician_relevance_weight * R) + (settings.clinician_activity_weight * A)
        
        return {
            "score": final_score,
            "relevance_score": R,
            "activity_score": A,
            "expertise_match_score": R_exp,
            "tags_match_score": R_tags,
            "login_recency_score": A_login,
            "response_time_score": A_resp,
            "semantic_similarity": semantic_similarity
        }
    
    async def calculate_post_score(
        self,
        post: Post,
        user: User,
        preference_mappings: Dict[str, List[str]],
        now: datetime,
        query_embedding: Optional[List[float]] = None
    ) -> Dict[str, float]:
        """
        Calculate post recommendation score using embeddings
        
        Returns dict with all score components
        """
        # Only rank for caretakers
        if user.type != "caretaker":
            return {
                "score": 0.0,
                "relevance_score": 0.0,
                "expertise_match_score": 0.0,
                "location_score": 0.0,
                "format_score": 0.0,
                "recency_score": 0.0,
                "semantic_similarity": 0.0
            }
        
        # 1. Relevance Score (R) - Using embeddings
        # Get mapped tags for user preferences
        mapped_tags = set()
        for preference in user.preferences:
            if preference in preference_mappings:
                mapped_tags.update(preference_mappings[preference])
            else:
                mapped_tags.add(preference)
        
        # Calculate semantic similarity between preferences and post tags
        if user.preferences and post.tags:
            # Create preference text
            preference_text = " ".join(user.preferences)
            
            # Get preference embedding if not provided
            if query_embedding is None:
                query_embedding = await self.embedding_service.get_embedding(preference_text)
            
            # Get post tags embedding
            post_tags_text = " ".join(post.tags)
            if post_tags_text:
                post_tags_embedding = await self.embedding_service.get_embedding(post_tags_text)
                semantic_similarity = self.embedding_service.cosine_similarity(
                    query_embedding, post_tags_embedding
                )
            else:
                semantic_similarity = 0.0
            
            # Also calculate traditional tag matching
            match_count = len(mapped_tags & set(post.tags))
            R = match_count / max(len(user.preferences), 1)
            
            # Combine traditional matching with semantic similarity
            R = (R + semantic_similarity) / 2.0
        else:
            R = 0.0
            semantic_similarity = 0.0
        
        # 2. Expertise Match (E)
        if post.clinician_expertise and mapped_tags:
            E = 1.0 if post.clinician_expertise in mapped_tags else 0.0
        else:
            E = 0.0
        
        # 3. Location Score (L)
        if user.state:
            if post.location == user.state:
                L = settings.location_exact_match
            elif is_in_same_region(post.location, user.state):
                L = settings.location_region_match
            elif post.location in ["US", "National", "Global"]:
                L = settings.location_national_match
            else:
                L = settings.location_other_match
        else:
            # If no user state, give default score for national/global
            if post.location in ["US", "National", "Global"]:
                L = settings.location_national_match
            else:
                L = settings.location_other_match
        
        # 4. Format Weight (F)
        format_weights = {
            "video": settings.format_video_weight,
            "image": settings.format_image_weight,
            "text": settings.format_text_weight
        }
        F = format_weights.get(post.content_type.value, settings.format_text_weight)
        
        # 5. Recency Decay (D)
        days_old = (now - post.timestamp).days
        D = exp(-settings.post_recency_decay_lambda * days_old)
        
        # Weighted sum
        score = (
            settings.post_relevance_weight * R +
            settings.post_expertise_weight * E +
            settings.post_location_weight * L +
            settings.post_format_weight * F +
            settings.post_recency_weight * D
        )
        
        return {
            "score": score,
            "relevance_score": R,
            "expertise_match_score": E,
            "location_score": L,
            "format_score": F,
            "recency_score": D,
            "semantic_similarity": semantic_similarity
        }


# Singleton instance
_scoring_service: Optional[ScoringService] = None


def get_scoring_service() -> ScoringService:
    """Get singleton scoring service instance"""
    global _scoring_service
    if _scoring_service is None:
        _scoring_service = ScoringService()
    return _scoring_service

