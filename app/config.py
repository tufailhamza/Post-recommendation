from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""
    
    # API Settings
    app_name: str = "Ariadne Recommendation Service"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # OpenAI Settings
    openai_api_key: str
    openai_model: str = "text-embedding-3-small"
    openai_embedding_dimensions: int = 1536
    
    # Scoring Weights - Clinician Recommendation
    clinician_relevance_weight: float = 3.0
    clinician_activity_weight: float = 1.0
    clinician_expertise_weight: float = 1.5
    clinician_tags_weight: float = 1.0
    clinician_login_weight: float = 0.6
    clinician_response_weight: float = 0.4
    clinician_login_decay_lambda: float = 0.1
    clinician_max_response_hours: float = 48.0
    
    # Scoring Weights - Post Recommendation
    post_relevance_weight: float = 2.0
    post_expertise_weight: float = 1.0
    post_location_weight: float = 1.0
    post_format_weight: float = 2.0
    post_recency_weight: float = 1.0
    post_recency_decay_lambda: float = 0.02
    
    # Format Weights
    format_video_weight: float = 1.0
    format_image_weight: float = 0.7
    format_text_weight: float = 0.4
    
    # Location Scores
    location_exact_match: float = 1.0
    location_region_match: float = 0.7
    location_national_match: float = 0.4
    location_other_match: float = 0.1
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

