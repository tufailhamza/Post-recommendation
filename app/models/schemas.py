from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum


class UserType(str, Enum):
    CARETAKER = "caretaker"
    CLINICIAN = "clinician"


class ContentType(str, Enum):
    VIDEO = "video"
    IMAGE = "image"
    TEXT = "text"


class User(BaseModel):
    """User model"""
    user_id: str
    type: UserType
    preferences: Optional[List[str]] = Field(default_factory=list, description="Content preferences for caretakers")
    state: Optional[str] = Field(None, description="State location for caretakers")


class ClinicianProfile(BaseModel):
    """Clinician profile model"""
    clinician_id: str
    areas_of_expertise: List[str] = Field(default_factory=list, description="List of expertise areas")
    post_tags: List[str] = Field(default_factory=list, description="All tags from clinician's posts")
    last_login_timestamp: datetime
    avg_response_time_hours: float = Field(default=48.0, description="Average response time in hours")
    name: Optional[str] = None
    bio: Optional[str] = None


class Post(BaseModel):
    """Post model"""
    post_id: str
    content_type: ContentType
    tags: List[str] = Field(default_factory=list, description="Post tags/categories")
    location: str = Field(description="State, National, or Global")
    timestamp: datetime
    clinician_id: Optional[str] = Field(None, description="ID of clinician who authored the post")
    clinician_expertise: Optional[str] = Field(None, description="Clinician's area of expertise if applicable")
    title: Optional[str] = None
    content: Optional[str] = None


class ClinicianRecommendationRequest(BaseModel):
    """Request model for clinician recommendations"""
    query: str = Field(..., description="Parent/caretaker query text")
    limit: Optional[int] = Field(default=10, ge=1, le=100, description="Maximum number of recommendations")


class RankedClinician(BaseModel):
    """Ranked clinician with score breakdown"""
    clinician: ClinicianProfile
    score: float = Field(..., description="Final weighted score")
    relevance_score: float = Field(..., description="Relevance component score")
    activity_score: float = Field(..., description="Activity component score")
    expertise_match_score: float = Field(..., description="Expertise match component")
    tags_match_score: float = Field(..., description="Tags match component")
    login_recency_score: float = Field(..., description="Login recency component")
    response_time_score: float = Field(..., description="Response time component")
    semantic_similarity: float = Field(..., description="OpenAI embedding similarity score")


class ClinicianRecommendationResponse(BaseModel):
    """Response model for clinician recommendations"""
    query: str
    recommendations: List[RankedClinician]
    total_clinicians: int
    processing_time_ms: float


class PostRecommendationRequest(BaseModel):
    """Request model for post recommendations"""
    user: User
    limit: Optional[int] = Field(default=20, ge=1, le=100, description="Maximum number of posts")
    preference_mappings: Optional[dict] = Field(
        default_factory=dict,
        description="Mapping of preferences to expertise areas"
    )


class RankedPost(BaseModel):
    """Ranked post with score breakdown"""
    post: Post
    score: float = Field(..., description="Final weighted score")
    relevance_score: float = Field(..., description="Preference match score")
    expertise_match_score: float = Field(..., description="Expertise match score")
    location_score: float = Field(..., description="Location match score")
    format_score: float = Field(..., description="Content format score")
    recency_score: float = Field(..., description="Recency decay score")
    semantic_similarity: Optional[float] = Field(None, description="OpenAI embedding similarity score")


class PostRecommendationResponse(BaseModel):
    """Response model for post recommendations"""
    user: User
    recommendations: List[RankedPost]
    total_posts: int
    processing_time_ms: float

