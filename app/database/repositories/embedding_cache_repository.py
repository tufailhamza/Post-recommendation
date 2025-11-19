from typing import Optional
from sqlalchemy.orm import Session
from app.database.models import EmbeddingCache
from datetime import datetime, timedelta
import hashlib
import json


class EmbeddingCacheRepository:
    """Repository for embedding cache operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def _hash_text(self, text: str) -> str:
        """Generate hash for text"""
        return hashlib.sha256(text.encode()).hexdigest()
    
    def get(self, text: str, model: str) -> Optional[EmbeddingCache]:
        """Get cached embedding"""
        text_hash = self._hash_text(f"{model}:{text}")
        cache = self.db.query(EmbeddingCache).filter(
            EmbeddingCache.text_hash == text_hash
        ).first()
        
        if cache:
            # Update last used
            cache.last_used = datetime.utcnow()
            cache.usage_count += 1
            self.db.commit()
        
        return cache
    
    def set(
        self,
        text: str,
        embedding: list,
        model: str,
        dimensions: int
    ) -> EmbeddingCache:
        """Cache embedding"""
        text_hash = self._hash_text(f"{model}:{text}")
        
        # Check if exists
        cache = self.get(text, model)
        if cache:
            return cache
        
        # Create new cache entry
        cache = EmbeddingCache(
            text_hash=text_hash,
            text=text,
            embedding=json.dumps(embedding),
            model=model,
            dimensions=dimensions
        )
        self.db.add(cache)
        self.db.commit()
        self.db.refresh(cache)
        return cache
    
    def cleanup_old_cache(self, days: int = 90) -> int:
        """Remove old unused cache entries"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        deleted = self.db.query(EmbeddingCache).filter(
            EmbeddingCache.last_used < cutoff_date
        ).delete()
        self.db.commit()
        return deleted

