from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, Text, JSON, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from datetime import datetime
import uuid
from app.database.base import Base


class User(Base):
    """User model"""
    __tablename__ = "users"
    
    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False)
    user_type = Column(String(20), nullable=False, index=True)  # caretaker or clinician
    preferences = Column(ARRAY(String), default=[])
    state = Column(String(50), nullable=True, index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    
    # Relationships
    feedbacks = relationship("Feedback", back_populates="user", cascade="all, delete-orphan")
    recommendation_logs = relationship("RecommendationLog", back_populates="user", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_user_type_state', 'user_type', 'state'),
    )


class Clinician(Base):
    """Clinician model"""
    __tablename__ = "clinicians"
    
    clinician_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, unique=True)
    name = Column(String(255), nullable=False)
    bio = Column(Text, nullable=True)
    areas_of_expertise = Column(ARRAY(String), default=[])
    post_tags = Column(ARRAY(String), default=[])
    last_login_timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    avg_response_time_hours = Column(Float, default=48.0)
    total_recommendations = Column(Integer, default=0)
    total_clicks = Column(Integer, default=0)
    rating = Column(Float, default=0.0)
    is_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    posts = relationship("Post", back_populates="clinician", cascade="all, delete-orphan")
    recommendation_logs = relationship("RecommendationLog", back_populates="clinician", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_clinician_expertise', 'areas_of_expertise', postgresql_using='gin'),
        Index('idx_clinician_tags', 'post_tags', postgresql_using='gin'),
        Index('idx_clinician_active_login', 'is_active', 'last_login_timestamp'),
    )


class Post(Base):
    """Post model"""
    __tablename__ = "posts"
    
    post_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    clinician_id = Column(UUID(as_uuid=True), ForeignKey("clinicians.clinician_id"), nullable=True)
    content_type = Column(String(20), nullable=False, index=True)  # video, image, text
    tags = Column(ARRAY(String), default=[])
    location = Column(String(100), nullable=False, index=True)
    title = Column(String(500), nullable=True)
    content = Column(Text, nullable=True)
    clinician_expertise = Column(String(255), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    comments_count = Column(Integer, default=0)
    engagement_score = Column(Float, default=0.0)
    is_published = Column(Boolean, default=True, index=True)
    is_featured = Column(Boolean, default=False, index=True)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    clinician = relationship("Clinician", back_populates="posts")
    recommendation_logs = relationship("RecommendationLog", back_populates="post", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_post_tags', 'tags', postgresql_using='gin'),
        Index('idx_post_location_type', 'location', 'content_type'),
        Index('idx_post_timestamp_published', 'timestamp', 'is_published'),
    )


class RecommendationLog(Base):
    """Log of all recommendations made"""
    __tablename__ = "recommendation_logs"
    
    log_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True)
    clinician_id = Column(UUID(as_uuid=True), ForeignKey("clinicians.clinician_id"), nullable=True, index=True)
    post_id = Column(UUID(as_uuid=True), ForeignKey("posts.post_id"), nullable=True, index=True)
    recommendation_type = Column(String(50), nullable=False, index=True)  # clinician or post
    query = Column(Text, nullable=True)
    score = Column(Float, nullable=False)
    rank = Column(Integer, nullable=False)
    was_clicked = Column(Boolean, default=False)
    was_selected = Column(Boolean, default=False)
    session_id = Column(String(255), nullable=True, index=True)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = relationship("User", back_populates="recommendation_logs")
    clinician = relationship("Clinician", back_populates="recommendation_logs")
    post = relationship("Post", back_populates="recommendation_logs")
    
    __table_args__ = (
        Index('idx_log_user_type', 'user_id', 'recommendation_type', 'created_at'),
        Index('idx_log_clicked', 'was_clicked', 'created_at'),
    )


class Feedback(Base):
    """User feedback on recommendations"""
    __tablename__ = "feedback"
    
    feedback_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=False, index=True)
    recommendation_type = Column(String(50), nullable=False)
    target_id = Column(UUID(as_uuid=True), nullable=False, index=True)  # clinician_id or post_id
    rating = Column(Integer, nullable=True)  # 1-5
    is_helpful = Column(Boolean, nullable=True)
    comment = Column(Text, nullable=True)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = relationship("User", back_populates="feedbacks")
    
    __table_args__ = (
        Index('idx_feedback_user_type', 'user_id', 'recommendation_type'),
    )


class EmbeddingCache(Base):
    """Cache for OpenAI embeddings"""
    __tablename__ = "embedding_cache"
    
    cache_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    text_hash = Column(String(64), unique=True, nullable=False, index=True)
    text = Column(Text, nullable=False)
    embedding = Column(JSON, nullable=False)  # Store as JSON array
    model = Column(String(100), nullable=False)
    dimensions = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_used = Column(DateTime, default=datetime.utcnow, index=True)
    usage_count = Column(Integer, default=1)
    
    __table_args__ = (
        Index('idx_cache_hash', 'text_hash'),
        Index('idx_cache_last_used', 'last_used'),
    )


class AnalyticsEvent(Base):
    """Analytics events tracking"""
    __tablename__ = "analytics_events"
    
    event_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.user_id"), nullable=True, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    event_name = Column(String(255), nullable=False, index=True)
    properties = Column(JSON, default={})
    session_id = Column(String(255), nullable=True, index=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    __table_args__ = (
        Index('idx_analytics_type_time', 'event_type', 'created_at'),
        Index('idx_analytics_session', 'session_id', 'created_at'),
    )


class ABTest(Base):
    """A/B testing configuration"""
    __tablename__ = "ab_tests"
    
    test_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_name = Column(String(255), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, index=True)
    variant_a_config = Column(JSON, nullable=False)
    variant_b_config = Column(JSON, nullable=False)
    traffic_split = Column(Float, default=0.5)  # 0.0 to 1.0
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=True)
    results = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

